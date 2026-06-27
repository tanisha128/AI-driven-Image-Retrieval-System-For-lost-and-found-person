"""
Pipeline B: SEARCH / SIGHTING

Search for missing person matches based on a sighting image.
Implements composite scoring with face similarity, age, gender, and proximity matching.

Backed by ChromaDB (replaces Milvus).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from haversine import haversine, Unit

import chromadb

logger = logging.getLogger(__name__)


# ============================================================================
# Data Models
# ============================================================================


@dataclass(slots=True)
class SightingCandidate:
    """A raw candidate returned from ChromaDB search"""

    person_id: str
    chroma_id: str
    face_similarity: float  # cosine similarity (0-1 for normalised vectors)
    gender: str | None
    age: int | None                   # age at time of incident (reported_age)
    latitude: float | None
    longitude: float | None
    date_of_incident_iso: str | None  # ISO-8601 date when person went missing


@dataclass(slots=True)
class ScoredCandidate:
    """A candidate with composite score breakdown"""

    person_id: str
    face_similarity: float
    age_score: float
    gender_score: float
    proximity_score: float
    composite_score: float
    match_label: str  # "STRONG_MATCH", "POSSIBLE_MATCH", "NO_MATCH"


@dataclass(slots=True)
class PipelineBConfig:
    """Configuration for Pipeline B search"""

    # Search params
    limit: int = 20
    face_similarity_threshold: float = 0.35

    # Grouping
    group_by_person: bool = True  # Keep max score per person

    # Scoring weights
    face_weight: float = 0.70
    age_weight: float = 0.10
    gender_weight: float = 0.10
    proximity_weight: float = 0.10

    # Thresholds
    strong_match_threshold: float = 0.75
    possible_match_threshold: float = 0.55

    # Age tolerance
    age_tolerance_years: int = 10

    # Geo proximity boundaries
    proximity_close_km: float = 5.0   # score = 1.0
    proximity_medium_km: float = 20.0  # score = 0.5

    def __post_init__(self) -> None:
        """Validate configuration"""
        weights_sum = (
            self.face_weight + self.age_weight + self.gender_weight + self.proximity_weight
        )
        if abs(weights_sum - 1.0) > 0.001:
            raise ValueError(
                f"Weights must sum to 1.0, got {weights_sum}. "
                f"(face={self.face_weight}, age={self.age_weight}, "
                f"gender={self.gender_weight}, proximity={self.proximity_weight})"
            )


# ============================================================================
# Pipeline B Search Service  (ChromaDB backend)
# ============================================================================


class SightingSearchService:
    """
    Pipeline B: Search a sighting against stored missing person cases.

    Workflow:
    1. Build metadata filter (source_type=CASE, is_active=True + optional gender/age)
    2. ANN search in ChromaDB (cosine distance, top K)
    3. Score filtering (keep >= 0.50 face similarity)
    4. Compute composite scores (face, age, gender, proximity)
    5. Group by person_id (keep max per person)
    6. Classify by threshold (STRONG, POSSIBLE, NONE)
    7. Return top matches with breakdown
    """

    def __init__(
        self,
        collection: chromadb.Collection,
        config: PipelineBConfig | None = None,
    ) -> None:
        """Initialize Pipeline B search service"""
        self.collection = collection
        self.config = config or PipelineBConfig()
        logger.info(
            f"SightingSearchService (ChromaDB) initialised: "
            f"limit={self.config.limit}"
        )

    # ========================================================================
    # Step 1: Filter Expression Building
    # ========================================================================

    def build_where_filter(self, metadata: dict[str, Any]) -> dict[str, Any] | None:
        """
        Build a ChromaDB `where` filter dict.

        Mandatory:
          source_type == "CASE"
          is_active == True

        Optional:
          gender == input_gender  (normalised)

        Note: ChromaDB does not support range queries on integers, so the age
        range filter that Milvus supported is dropped here — age scoring still
        happens in the composite step below.
        """
        conditions: list[dict[str, Any]] = [
            {"source_type": {"$eq": "CASE"}},
            {"is_active": {"$eq": True}},
        ]

        if metadata.get("gender"):
            gender = metadata["gender"].strip().lower()
            if gender in ("m", "male"):
                conditions.append({"gender": {"$eq": "male"}})
            elif gender in ("f", "female"):
                conditions.append({"gender": {"$eq": "female"}})
            elif gender in ("other", "nonbinary", "non-binary", "nb"):
                conditions.append({"gender": {"$eq": "other"}})

        if len(conditions) == 1:
            return conditions[0]
        return {"$and": conditions}

    # ========================================================================
    # Step 2: ChromaDB ANN Search
    # ========================================================================

    def search_chroma(
        self, embedding: list[float], where: dict[str, Any] | None = None
    ) -> list[SightingCandidate]:
        """
        Execute ANN search in ChromaDB.

        ChromaDB cosine distance ∈ [0, 2].
        We convert to similarity = 1 − distance.
        """
        count = self.collection.count()
        if count == 0:
            logger.info("ChromaDB collection is empty")
            return []

        n_results = min(self.config.limit, count)

        query_kwargs: dict[str, Any] = {
            "query_embeddings": [embedding],
            "n_results": n_results,
            "include": ["metadatas", "distances"],
        }
        if where:
            query_kwargs["where"] = where

        try:
            results = self.collection.query(**query_kwargs)
        except Exception as exc:
            logger.error(f"ChromaDB query failed: {exc}")
            raise

        ids = results.get("ids", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        candidates: list[SightingCandidate] = []
        for doc_id, meta, dist in zip(ids, metadatas, distances):
            similarity = 1.0 - float(dist)  # cosine conversion
            if similarity >= self.config.face_similarity_threshold:
                age_raw = meta.get("age")
                lat_raw = meta.get("latitude")
                lon_raw = meta.get("longitude")
                candidates.append(
                    SightingCandidate(
                        person_id=str(meta.get("person_id", "")),
                        chroma_id=doc_id,
                        face_similarity=similarity,
                        gender=meta.get("gender"),
                        age=int(age_raw) if age_raw is not None else None,
                        latitude=float(lat_raw) if lat_raw is not None else None,
                        longitude=float(lon_raw) if lon_raw is not None else None,
                        date_of_incident_iso=meta.get("date_of_incident_iso"),
                    )
                )

        logger.info(
            f"ChromaDB search returned {len(candidates)} candidates "
            f"(filtered from {len(ids)} by threshold {self.config.face_similarity_threshold})"
        )
        return candidates

    # ========================================================================
    # Step 4: Composite Scoring Engine
    # ========================================================================

    def compute_age_score(
        self,
        stored_age: int | None,
        sighting_age: int | None,
        date_of_incident_iso: str | None = None,
        sighting_date: "date | None" = None,
    ) -> float | None:
        """
        Compute age similarity score (0.0 to 1.0).

        Two-tier age resolution:

        TIER 1 — Incident date + age at incident (drift-corrected, primary)
          If both date_of_incident_iso and stored_age are provided:
            years_elapsed    = (sighting_date - date_of_incident).days / 365.25
            current_expected = stored_age + years_elapsed
          Example:
            age=25 when reported missing on 2020-01-01
            sighting_date = 2025-06-01  →  elapsed = 5.4 yrs
            current_expected = 25 + 5.4 = 30.4

        TIER 2 — Static integer fallback
          Direct: |stored_age - sighting_age|
          Used when date_of_incident is not available.

        Scoring bands:
          |diff| <= 2 years  → 1.0
          |diff| <= 5 years  → 0.5
          otherwise          → 0.0
          either age None    → 0.0
        """
        from datetime import date as _date

        ref_date: _date = sighting_date or _date.today()
        current_expected_age: float | None = None

        # ── Tier 1: Incident date + age at incident (drift-corrected) ──────────
        if date_of_incident_iso and stored_age is not None:
            try:
                incident_date = _date.fromisoformat(date_of_incident_iso)
                years_elapsed = (ref_date - incident_date).days / 365.25
                current_expected_age = stored_age + years_elapsed
                logger.debug(
                    f"Age (drift-corrected): age_at_incident={stored_age}, "
                    f"incident={date_of_incident_iso}, elapsed={years_elapsed:.2f}y, "
                    f"expected_age={current_expected_age:.1f}"
                )
            except (ValueError, OverflowError) as exc:
                logger.warning(f"Invalid date_of_incident_iso '{date_of_incident_iso}': {exc}")

        # ── Tier 2: Static integer fallback ────────────────────────────────────
        if current_expected_age is None:
            current_expected_age = float(stored_age) if stored_age is not None else None

        # ── Score ──────────────────────────────────────────────────────────────
        if current_expected_age is None or sighting_age is None:
            return None

        age_diff = abs(current_expected_age - sighting_age)
        if age_diff <= 2:
            return 1.0
        elif age_diff <= 5:
            return 0.5
        return 0.0

    def compute_gender_score(
        self, stored_gender: str | None, sighting_gender: str | None
    ) -> float | None:
        """1.0 if match, 0.0 if no match, None if signal unavailable."""

        def normalize(value: str | None) -> str | None:
            if not value:
                return None
            n = value.strip().lower()
            if n in ("m", "male"):
                return "male"
            if n in ("f", "female"):
                return "female"
            if n in ("other", "nonbinary", "non-binary", "nb"):
                return "other"
            if n in ("unknown", "u", ""):
                return None
            return n

        s = normalize(stored_gender)
        t = normalize(sighting_gender)
        if s is None or t is None:
            return None
        return 1.0 if s == t else 0.0

    def compute_proximity_score(
        self,
        stored_lat: float | None,
        stored_lon: float | None,
        sighting_lat: float | None,
        sighting_lon: float | None,
    ) -> float | None:
        """
        Proximity score based on Haversine distance.

        - 1.0 if <= 5 km
        - 0.5 if <= 20 km
        - 0.0 otherwise / missing coords
        """
        if (
            stored_lat is None
            or stored_lon is None
            or sighting_lat is None
            or sighting_lon is None
        ):
            return None

        try:
            distance_km = haversine(
                (stored_lat, stored_lon),
                (sighting_lat, sighting_lon),
                unit=Unit.KILOMETERS,
            )
            if distance_km <= self.config.proximity_close_km:
                return 1.0
            elif distance_km <= self.config.proximity_medium_km:
                return 0.5
            return 0.0
        except ValueError as exc:
            logger.warning(f"Invalid coordinates for proximity calculation: {exc}")
            return None

    def compute_final_score(
        self,
        candidate: SightingCandidate,
        sighting_metadata: dict[str, Any],
    ) -> ScoredCandidate:
        """Weighted composite score from individual components."""
        from datetime import date as _date

        face_sim = candidate.face_similarity

        # Parse sighting_date from metadata if provided, otherwise use today
        sighting_date: _date | None = None
        raw_sighting_date = sighting_metadata.get("sighting_date")
        if raw_sighting_date:
            try:
                sighting_date = _date.fromisoformat(str(raw_sighting_date))
            except (ValueError, TypeError):
                sighting_date = None

        age_score = self.compute_age_score(
            stored_age=candidate.age,
            sighting_age=sighting_metadata.get("age"),
            date_of_incident_iso=candidate.date_of_incident_iso,
            sighting_date=sighting_date,
        )
        gender_score = self.compute_gender_score(
            stored_gender=candidate.gender,
            sighting_gender=sighting_metadata.get("gender"),
        )
        proximity_score = self.compute_proximity_score(
            stored_lat=candidate.latitude,
            stored_lon=candidate.longitude,
            sighting_lat=sighting_metadata.get("latitude"),
            sighting_lon=sighting_metadata.get("longitude"),
        )

        weighted_sum = self.config.face_weight * face_sim
        active_weight = self.config.face_weight

        if age_score is not None:
            weighted_sum += self.config.age_weight * age_score
            active_weight += self.config.age_weight
        else:
            age_score = 0.0

        if gender_score is not None:
            weighted_sum += self.config.gender_weight * gender_score
            active_weight += self.config.gender_weight
        else:
            gender_score = 0.0

        if proximity_score is not None:
            weighted_sum += self.config.proximity_weight * proximity_score
            active_weight += self.config.proximity_weight
        else:
            proximity_score = 0.0

        composite = weighted_sum / active_weight if active_weight > 0 else 0.0

        if composite >= self.config.strong_match_threshold:
            label = "STRONG_MATCH"
        elif composite >= self.config.possible_match_threshold:
            label = "POSSIBLE_MATCH"
        else:
            label = "NO_MATCH"

        return ScoredCandidate(
            person_id=candidate.person_id,
            face_similarity=round(face_sim, 4),
            age_score=round(age_score, 4),
            gender_score=round(gender_score, 4),
            proximity_score=round(proximity_score, 4),
            composite_score=round(composite, 4),
            match_label=label,
        )

    # ========================================================================
    # Step 5: Grouping Logic
    # ========================================================================

    def group_by_person_id(
        self, scored_candidates: list[ScoredCandidate]
    ) -> list[ScoredCandidate]:
        """Keep only the best-scoring match per person_id."""
        best: dict[str, ScoredCandidate] = {}
        for cand in scored_candidates:
            pid = cand.person_id
            if pid not in best or cand.composite_score > best[pid].composite_score:
                best[pid] = cand

        result = list(best.values())
        logger.info(f"Grouped {len(scored_candidates)} matches → {len(result)} unique persons")
        return result

    # ========================================================================
    # Step 6 & 7: Threshold & Output
    # ========================================================================

    def pipeline_b_search(
        self,
        embedding: list[float],
        sighting_metadata: dict[str, Any],
        top_n: int = 3,
    ) -> dict[str, Any]:
        """
        Execute full Pipeline B: Search + Score + Rank.

        Returns:
            {
                "top_matches": [...],
                "total_candidates": N,
                "threshold_decision": "strong_match|possible_match|no_match"
            }
        """
        logger.info("Starting Pipeline B search (ChromaDB backend)")

        try:
            # Step 1: Build filter
            where = self.build_where_filter(sighting_metadata)

            # Step 2 & 3: Search & threshold filter
            candidates = self.search_chroma(embedding, where)

            if not candidates:
                logger.info("No candidates found after ChromaDB search")
                return {
                    "top_matches": [],
                    "total_candidates": 0,
                    "threshold_decision": "no_match",
                }

            # Step 4: Score
            scored = [self.compute_final_score(c, sighting_metadata) for c in candidates]

            # Step 5: Group
            grouped = self.group_by_person_id(scored)

            # Sort by composite score descending
            grouped.sort(key=lambda x: x.composite_score, reverse=True)

            # Step 6 & 7: Extract top N
            top_matches = [
                {
                    "person_id": s.person_id,
                    "score": s.composite_score,
                    "label": s.match_label,
                    "face_similarity": s.face_similarity,
                    "age_score": s.age_score,
                    "gender_score": s.gender_score,
                    "proximity_score": s.proximity_score,
                }
                for s in grouped[:top_n]
            ]

            threshold_decision = top_matches[0]["label"].lower() if top_matches else "no_match"

            result = {
                "top_matches": top_matches,
                "total_candidates": len(grouped),
                "threshold_decision": threshold_decision,
            }

            logger.info(
                f"Pipeline B complete: {len(top_matches)} top matches, "
                f"decision={threshold_decision}"
            )
            return result

        except Exception as exc:
            logger.error(f"Pipeline B search failed: {exc}")
            raise
