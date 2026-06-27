"""
Unified API Router — Hope in Pixels
====================================
Provides the frontend-facing REST contract:

  POST /api/missing/report          → Pipeline A (store missing person)
  POST /api/found/report            → Pipeline B (search sighting)
  POST /api/match/run               → Pipeline A + B combined
  GET  /api/matches                 → List stored matches (case_matches table)
  GET  /api/dashboard/stats         → Aggregate stats for dashboard
  PUT  /api/matches/{match_id}/confirm  → Confirm a match
  PUT  /api/matches/{match_id}/reject   → Reject a match

All responses follow the standard envelope:
  { "success": bool, "message": str, "data": {}, "errors": [] }
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date as dt_date
from datetime import datetime, timezone
import logging
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import Text, and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from src.db.models import CaseMatch, Location, MatchResult, Person
from src.db.session import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Frontend API"])
PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPLOADS_ROOT = PROJECT_ROOT / "uploads"
DATASET_ROOT = PROJECT_ROOT / "dataset"


# ─── Standard response helper ────────────────────────────────────────────────

def ok(data: Any = None, message: str = "Success") -> dict[str, Any]:
    return {"success": True, "message": message, "data": data or {}, "errors": []}


def err(message: str, errors: list[str] | None = None, code: int = 400):
    raise HTTPException(
        status_code=code,
        detail={"success": False, "message": message, "data": {}, "errors": errors or [message]},
    )


def to_public_image_path(path: str | None) -> str | None:
    if not path:
        return None

    normalized = path.replace("\\", "/")
    if normalized.startswith("/uploads/") or normalized.startswith("/dataset/"):
        return normalized
    if normalized.startswith("uploads/") or normalized.startswith("dataset/"):
        return "/" + normalized
    if normalized.startswith("http://") or normalized.startswith("https://"):
        return normalized

    raw = Path(path)
    if not raw.is_absolute():
        return None

    resolved = raw.resolve()
    try:
        rel_upload = resolved.relative_to(UPLOADS_ROOT.resolve())
        rel_path_str = str(rel_upload).replace("\\", "/")
        return f"/uploads/{rel_path_str}"
    except ValueError:
        pass

    try:
        rel_dataset = resolved.relative_to(DATASET_ROOT.resolve())
        rel_path_str = str(rel_dataset).replace("\\", "/")
        return f"/dataset/{rel_path_str}"
    except ValueError:
        pass

    return None


# ─── GET /api/dashboard/stats ────────────────────────────────────────────────

@router.get("/dashboard/stats", summary="Dashboard statistics")
async def dashboard_stats(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """
    Return aggregate statistics for the admin dashboard.

    Returns counts of:
    - Total missing persons
    - Total sightings / found persons
    - Strong matches (confirmed)
    - Possible matches (pending)
    - Resolved cases (closed)
    - ChromaDB vector count
    """
    try:
        # --- PostgreSQL counts ---
        total_missing_q = await db.execute(
            select(func.count()).where(Person.record_type == "missing")
        )
        total_missing: int = total_missing_q.scalar() or 0

        total_found_q = await db.execute(
            select(func.count()).where(Person.record_type == "found")
        )
        total_found: int = total_found_q.scalar() or 0

        resolved_q = await db.execute(
            select(func.count()).where(Person.status == "closed")
        )
        resolved: int = resolved_q.scalar() or 0

        open_q = await db.execute(
            select(func.count()).where(Person.status == "open")
        )
        open_cases: int = open_q.scalar() or 0

        matched_q = await db.execute(
            select(func.count()).where(Person.status == "matched")
        )
        matched_cases: int = matched_q.scalar() or 0

        # --- case_matches counts ---
        total_matches_q = await db.execute(select(func.count()).select_from(CaseMatch))
        total_matches: int = total_matches_q.scalar() or 0

        strong_q = await db.execute(
            select(func.count())
            .select_from(CaseMatch)
            .where(CaseMatch.score >= 0.85)
        )
        strong_matches: int = strong_q.scalar() or 0

        possible_q = await db.execute(
            select(func.count())
            .select_from(CaseMatch)
            .where(and_(CaseMatch.score >= 0.65, CaseMatch.score < 0.85))
        )
        possible_matches: int = possible_q.scalar() or 0

        low_q = await db.execute(
            select(func.count())
            .select_from(CaseMatch)
            .where(CaseMatch.score < 0.65)
        )
        no_match_candidates: int = low_q.scalar() or 0

        pending_q = await db.execute(
            select(func.count())
            .select_from(CaseMatch)
            .where(CaseMatch.status == "pending")
        )
        pending_matches: int = pending_q.scalar() or 0

        rejected_q = await db.execute(
            select(func.count())
            .select_from(CaseMatch)
            .where(CaseMatch.status == "rejected")
        )
        rejected_matches: int = rejected_q.scalar() or 0

        confirmed_q = await db.execute(
            select(func.count())
            .select_from(CaseMatch)
            .where(CaseMatch.status == "confirmed")
        )
        confirmed_matches: int = confirmed_q.scalar() or 0

        # --- ChromaDB vector count (best-effort) ---
        vector_count = 0
        try:
            from src.services.chroma_service import ChromaService
            svc = ChromaService()
            vector_count = svc._get_collection().count()
        except Exception as e:
            logger.warning(f"ChromaDB count failed: {e}")

        data = {
            "persons": {
                "total_missing": total_missing,
                "total_found": total_found,
                "open_cases": open_cases,
                "matched_cases": matched_cases,
                "resolved_cases": resolved,
            },
            "matches": {
                "strong_matches": strong_matches,
                "possible_matches": possible_matches,
                "no_match_candidates": no_match_candidates,
                "pending_review": pending_matches,
                "confirmed": confirmed_matches,
                "rejected": rejected_matches,
                "total": total_matches,
            },
            "vector_db": {
                "total_vectors": vector_count,
                "backend": "chromadb",
            },
        }
        return ok(data, "Dashboard statistics loaded")

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Dashboard stats error: {exc}")
        raise HTTPException(500, detail={
            "success": False, "message": str(exc), "data": {}, "errors": [str(exc)]
        })


# ─── GET /api/dashboard/analytics ────────────────────────────────────────────

@router.get("/dashboard/analytics", summary="Enhanced dashboard analytics")
async def dashboard_analytics(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """
    Return comprehensive analytics data for enhanced dashboard visualizations:
    - Age distribution
    - Gender distribution
    - Timeline trends (cases over time)
    - Area-wise statistics
    - Match similarity distribution
    - Location data for heatmap
    """
    try:
        persons_q = await db.execute(
            select(
                Person.person_id,
                Person.record_type,
                Person.gender,
                Person.reported_age,
                Person.created_at,
            )
        )
        people = persons_q.all()

        locations_q = await db.execute(
            select(
                Location.person_id,
                Location.address,
                Location.city,
                Location.state,
                Location.latitude,
                Location.longitude,
                Location.recorded_at,
            )
        )
        locations = locations_q.all()

        scores_q = await db.execute(select(CaseMatch.score))
        match_scores = [float(score) for score in scores_q.scalars().all()]

        # ── Age Distribution ──
        age_bins = {
            "0-10": 0,
            "10-20": 0,
            "20-30": 0,
            "30-40": 0,
            "40-50": 0,
            "50-60": 0,
            "60-70": 0,
            "70+": 0,
        }
        for person in people:
            age = person.reported_age
            if age is None:
                continue
            if age < 10:
                age_bins["0-10"] += 1
            elif age < 20:
                age_bins["10-20"] += 1
            elif age < 30:
                age_bins["20-30"] += 1
            elif age < 40:
                age_bins["30-40"] += 1
            elif age < 50:
                age_bins["40-50"] += 1
            elif age < 60:
                age_bins["50-60"] += 1
            elif age < 70:
                age_bins["60-70"] += 1
            else:
                age_bins["70+"] += 1
        age_distribution = [{"range": bucket, "count": count} for bucket, count in age_bins.items()]

        # ── Gender Distribution ──
        gender_counts: dict[str, int] = defaultdict(int)
        for person in people:
            if person.gender:
                gender_counts[str(person.gender).capitalize()] += 1
        gender_distribution = [{"gender": label, "count": count} for label, count in gender_counts.items()]

        # ── Timeline Trends (last 6 months, current month included) ──
        now = datetime.now(timezone.utc)

        def shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
            month_index = (year * 12 + (month - 1)) + delta
            return month_index // 12, (month_index % 12) + 1

        current_y, current_m = now.year, now.month
        month_keys: list[tuple[str, str]] = []
        for offset in range(-5, 1):
            y, m = shift_month(current_y, current_m, offset)
            key = f"{y:04d}-{m:02d}"
            label = datetime(y, m, 1, tzinfo=timezone.utc).strftime("%b %Y")
            month_keys.append((key, label))

        timeline_map = {key: {"month": label, "missing": 0, "found": 0} for key, label in month_keys}
        for person in people:
            created_at = person.created_at
            if created_at is None:
                continue
            key = f"{created_at.year:04d}-{created_at.month:02d}"
            bucket = timeline_map.get(key)
            if bucket is None:
                continue
            if person.record_type == "missing":
                bucket["missing"] += 1
            elif person.record_type == "found":
                bucket["found"] += 1
        timeline_data = [timeline_map[key] for key, _ in month_keys]

        # ── Area-wise Statistics + Heatmap ──
        locations_by_person: dict[str, list[Any]] = defaultdict(list)
        for loc in locations:
            locations_by_person[str(loc.person_id)].append(loc)

        for person_id in locations_by_person:
            locations_by_person[person_id].sort(
                key=lambda loc: loc.recorded_at.isoformat() if loc.recorded_at else "",
                reverse=True,
            )

        area_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"missing": 0, "found": 0})
        heatmap_locations: list[dict[str, float]] = []

        for person in people:
            person_locs = locations_by_person.get(str(person.person_id), [])
            if not person_locs:
                continue

            primary_loc = person_locs[0]
            area = primary_loc.address or primary_loc.city or primary_loc.state or "Unknown"
            if person.record_type == "missing":
                area_stats[area]["missing"] += 1
            elif person.record_type == "found":
                area_stats[area]["found"] += 1

            if person.record_type == "missing":
                for loc in person_locs:
                    if loc.latitude is None or loc.longitude is None:
                        continue
                    heatmap_locations.append({"lat": float(loc.latitude), "lng": float(loc.longitude)})

        area_wise = [
            {"area": area, "missing": counts["missing"], "found": counts["found"]}
            for area, counts in sorted(
                area_stats.items(),
                key=lambda item: item[1]["missing"] + item[1]["found"],
                reverse=True,
            )
        ]

        # ── Match Similarity Distribution ──
        similarity_bins = {
            "0.50-0.60": 0,
            "0.60-0.70": 0,
            "0.70-0.75": 0,
            "0.75-0.85": 0,
            "0.85-0.95": 0,
            "0.95-1.00": 0,
        }
        for score in match_scores:
            if score < 0.60:
                similarity_bins["0.50-0.60"] += 1
            elif score < 0.70:
                similarity_bins["0.60-0.70"] += 1
            elif score < 0.75:
                similarity_bins["0.70-0.75"] += 1
            elif score < 0.85:
                similarity_bins["0.75-0.85"] += 1
            elif score < 0.95:
                similarity_bins["0.85-0.95"] += 1
            else:
                similarity_bins["0.95-1.00"] += 1
        similarity_distribution = [{"range": bucket, "count": count} for bucket, count in similarity_bins.items()]
        
        data = {
            "age_distribution": age_distribution,
            "gender_distribution": gender_distribution,
            "timeline_trends": timeline_data,
            "area_wise": area_wise,
            "similarity_distribution": similarity_distribution,
            "heatmap_locations": heatmap_locations
        }
        
        return ok(data, "Analytics data loaded")

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Dashboard analytics error: {exc}")
        raise HTTPException(500, detail={
            "success": False, "message": str(exc), "data": {}, "errors": [str(exc)]
        })


# ─── GET /api/matches ────────────────────────────────────────────────────────

@router.get("/matches", summary="List all case matches")
async def list_matches(
    status: str | None = None,    # "confirmed" | "pending" | "rejected"
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Return all case matches from the case_matches table.
    Optionally filter by status.
    """
    try:
        missing_person = aliased(Person)
        found_person = aliased(Person)

        query = (
            select(
                CaseMatch,
                missing_person.image_path.label("missing_image_path"),
                found_person.image_path.label("found_image_path"),
                missing_person.full_name.label("missing_full_name"),
                found_person.full_name.label("found_full_name"),
            )
            .join(missing_person, missing_person.person_id == CaseMatch.person_id)
            .outerjoin(found_person, func.cast(found_person.person_id, Text) == CaseMatch.sighting_id)
            .order_by(CaseMatch.created_at.desc())
        )
        if status:
            query = query.where(CaseMatch.status == status)
        query = query.limit(limit).offset(offset)

        result = await db.execute(query)
        rows = result.all()

        count_q = select(func.count(CaseMatch.id))
        if status:
            count_q = count_q.where(CaseMatch.status == status)
        total_result = await db.execute(count_q)
        total: int = total_result.scalar() or 0

        data = {
            "total": total,
            "limit": limit,
            "offset": offset,
            "matches": [
                {
                    "match_id": str(match.id),
                    "person_id": str(match.person_id),
                    "sighting_id": match.sighting_id,
                    "score": float(match.score),
                    "status": match.status,
                    "label": _score_label(float(match.score)),
                    "created_at": match.created_at.isoformat() if match.created_at else None,
                    "missing_image_path": to_public_image_path(missing_image_path),
                    "found_image_path": to_public_image_path(found_image_path),
                    "missing_full_name": missing_full_name,
                    "found_full_name": found_full_name,
                }
                for match, missing_image_path, found_image_path, missing_full_name, found_full_name in rows
            ],
        }
        return ok(data, f"Found {total} matches")

    except Exception as exc:
        logger.error(f"List matches error: {exc}")
        raise HTTPException(500, detail={
            "success": False, "message": str(exc), "data": {}, "errors": [str(exc)]
        })


# ─── PUT /api/matches/{match_id}/confirm ─────────────────────────────────────

@router.put("/matches/{match_id}/confirm", summary="Confirm a match")
async def confirm_match(
    match_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Set case_matches.status = 'confirmed' for the given match.
    Also updates the linked person's status to 'matched'.
    """
    try:
        match_uuid = UUID(match_id)
    except ValueError:
        err("match_id must be a valid UUID")

    async with db.begin():
        match = await db.get(CaseMatch, match_uuid)
        if match is None:
            raise HTTPException(404, detail={
                "success": False, "message": f"Match {match_id} not found",
                "data": {}, "errors": []
            })

        if match.status == "confirmed":
            return ok({"match_id": match_id, "status": "confirmed"}, "Already confirmed")

        match.status = "confirmed"

        # Update person status to 'matched'
        person = await db.get(Person, match.person_id)
        if person and person.status == "open":
            person.status = "matched"

    return ok(
        {"match_id": match_id, "status": "confirmed"},
        "Match confirmed successfully"
    )


# ─── PUT /api/matches/{match_id}/reject ──────────────────────────────────────

@router.put("/matches/{match_id}/reject", summary="Reject a match")
async def reject_match(
    match_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Set case_matches.status = 'rejected' for the given match."""
    try:
        match_uuid = UUID(match_id)
    except ValueError:
        err("match_id must be a valid UUID")

    async with db.begin():
        match = await db.get(CaseMatch, match_uuid)
        if match is None:
            raise HTTPException(404, detail={
                "success": False, "message": f"Match {match_id} not found",
                "data": {}, "errors": []
            })

        if match.status == "rejected":
            return ok({"match_id": match_id, "status": "rejected"}, "Already rejected")

        match.status = "rejected"

    return ok(
        {"match_id": match_id, "status": "rejected"},
        "Match rejected"
    )


# ─── POST /api/missing/report ─────────────────────────────────────────────────

@router.post("/missing/report", summary="Report a missing person (Pipeline A)")
async def report_missing_person(
    file: UploadFile = File(...),
    first_name: str | None = Form(default=None),
    last_name: str | None = Form(default=None),
    age: int | None = Form(default=None),
    date_of_incident: str | None = Form(default=None),
    gender: str | None = Form(default=None),
    location_lat: float | None = Form(default=None),
    location_lon: float | None = Form(default=None),
    location_name: str | None = Form(default=None),
    description: str | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Frontend alias for POST /cases/store (Pipeline A).
    Stores a missing person's face embedding + metadata.
    Returns standard envelope wrapping the store response.
    """
    from src.app import store_missing_person_case

    result = await store_missing_person_case(
        file=file,
        person_id=None,
        first_name=first_name,
        last_name=last_name,
        age=age,
        date_of_incident=date_of_incident,
        gender=gender,
        location_lat=location_lat,
        location_lon=location_lon,
        location_name=location_name,
        description=description,
        db=db,
    )
    return ok(result.model_dump(), "Missing person report filed successfully")


# ─── POST /api/found/report ───────────────────────────────────────────────────

@router.post("/found/report", summary="Report a found person / sighting (Pipeline B)")
async def report_found_person(
    file: UploadFile = File(...),
    sighting_age: int | None = Form(default=None),
    sighting_gender: str | None = Form(default=None),
    sighting_location_lat: float | None = Form(default=None),
    sighting_location_lon: float | None = Form(default=None),
    sighting_location_name: str | None = Form(default=None),
    sighting_date: str | None = Form(default=None),
    limit: int = Form(default=20),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Frontend alias for POST /cases/search (Pipeline B).
    Searches stored missing person cases against a sighting photo.
    Returns standard envelope with top matches + confidence scores.
    """
    from src.app import normalize_gender_for_db, persist_upload_image, search_sighting_against_cases

    raw = await file.read()
    filename = file.filename or "found_person.jpg"
    found_image_path = persist_upload_image(raw, filename, "found")
    await file.seek(0)

    result = await search_sighting_against_cases(
        file=file,
        sighting_age=sighting_age,
        sighting_gender=sighting_gender,
        sighting_location_lat=sighting_location_lat,
        sighting_location_lon=sighting_location_lon,
        sighting_location_name=sighting_location_name,
        sighting_date=sighting_date,
        limit=limit,
        db=db,
    )

    # Persist sighting as a `found` person record and store generated candidates.
    sighting_date_parsed: dt_date | None = None
    if sighting_date:
        try:
            sighting_date_parsed = dt_date.fromisoformat(sighting_date)
        except ValueError:
            err("sighting_date must be YYYY-MM-DD")

    found_person_uuid = uuid4()
    found_person_id = str(found_person_uuid)
    persisted_matches = 0
    async with db.begin():
        found_person = Person(
            person_id=found_person_uuid,
            record_type="found",
            full_name=None,
            gender=normalize_gender_for_db(sighting_gender),
            reported_age=sighting_age,
            date_of_incident=sighting_date_parsed,
            status="open",
            image_path=found_image_path,
        )
        db.add(found_person)
        await db.flush()

        if sighting_location_lat is not None or sighting_location_lon is not None or sighting_location_name:
            found_location = Location(
                person_id=found_person.person_id,
                location_type="found",
                latitude=sighting_location_lat,
                longitude=sighting_location_lon,
                address=sighting_location_name,
                city=sighting_location_name if sighting_location_name else None,
            )
            db.add(found_location)

        sighting_id = str(found_person.person_id)
        for match in result.get("top_matches", []):
            try:
                matched_person_uuid = UUID(str(match.get("person_id", "")))
            except ValueError:
                continue

            missing_person = await db.get(Person, matched_person_uuid)
            if missing_person is None:
                continue

            candidate = CaseMatch(
                person_id=matched_person_uuid,
                sighting_id=sighting_id,
                score=float(match.get("score", 0.0)),
                status="pending",
            )
            db.add(candidate)
            persisted_matches += 1

        found_person_id = str(found_person.person_id)

    # Annotate matches with badge color for frontend
    for match in result.get("top_matches", []):
        score = match.get("score", 0)
        match["badge_color"] = (
            "green" if score >= 0.85
            else "yellow" if score >= 0.65
            else "red"
        )
        match["badge_label"] = match.get("label", "NO_MATCH")

    result["found_person_id"] = found_person_id
    result["sighting_id"] = found_person_id
    result["persisted_matches"] = persisted_matches

    return ok(result, f"Search complete — {len(result.get('top_matches', []))} top matches found")


# ─── POST /api/match/run ──────────────────────────────────────────────────────

@router.post("/match/run", summary="Run full matching pipeline (B + C)")
async def run_matching(
    file: UploadFile = File(...),
    sighting_id: str = Form(...),
    sighting_age: int | None = Form(default=None),
    sighting_gender: str | None = Form(default=None),
    sighting_location_lat: float | None = Form(default=None),
    sighting_location_lon: float | None = Form(default=None),
    sighting_date: str | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Full pipeline: Pipeline B (ANN search + scoring) → Pipeline C (case linking).

    1. Extract face embedding from sighting photo
    2. Search ChromaDB for top candidates (Pipeline B)
    3. Pass candidates to Pipeline C for composite scoring + case persistence
    4. Return top 3 matches with confidence badges
    """
    import httpx

    # Step 1: Run Pipeline B
    from src.app import search_sighting_against_cases

    pipeline_b_result = await search_sighting_against_cases(
        file=file,
        sighting_age=sighting_age,
        sighting_gender=sighting_gender,
        sighting_location_lat=sighting_location_lat,
        sighting_location_lon=sighting_location_lon,
        sighting_location_name=None,
        sighting_date=sighting_date,
        limit=20,
        db=db,
    )

    top_matches = pipeline_b_result.get("top_matches", [])
    threshold_decision = pipeline_b_result.get("threshold_decision", "no_match")

    # Annotate with badge colors
    for match in top_matches:
        score = match.get("score", 0)
        match["badge_color"] = (
            "green" if score >= 0.85
            else "yellow" if score >= 0.65
            else "red"
        )

    data = {
        "sighting_id": sighting_id,
        "top_matches": top_matches[:3],
        "total_candidates": pipeline_b_result.get("total_candidates", 0),
        "threshold_decision": threshold_decision,
        "pipeline_b_complete": True,
    }

    return ok(data, f"Matching complete — decision: {threshold_decision}")


# ─── Helper ───────────────────────────────────────────────────────────────────

def _score_label(score: float) -> str:
    if score >= 0.85:
        return "STRONG_MATCH"
    if score >= 0.65:
        return "POSSIBLE_MATCH"
    return "NO_MATCH"
