from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ============================================================================
# Pydantic Models (for API requests/responses)
# ============================================================================


class CaseMetadata(BaseModel):
    """Metadata about a missing person case"""

    person_id: str | None = Field(default=None, description="PostgreSQL person_id (UUID)")
    first_name: str = Field(..., description="First name of missing person")
    last_name: str = Field(..., description="Last name of missing person")
    age: int = Field(..., ge=0, le=120, description="Age of missing person")
    gender: str = Field(..., description="Gender (M/F/Other)")
    location_lat: float | None = Field(default=None, description="Latitude where person was last seen")
    location_lon: float | None = Field(default=None, description="Longitude where person was last seen")
    location_name: str | None = Field(default=None, description="Human-readable location name")
    description: str | None = Field(default=None, description="Physical description notes")
    is_active: bool = Field(default=True, description="Whether case is active")
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class StoreCaseRequest(BaseModel):
    """Request to store a new missing person case"""

    file: bytes = Field(...)  # This will be handled separately in multipart
    filename: str = Field(default="image.jpg")
    case_metadata: CaseMetadata = Field(...)


class StoreCaseResponse(BaseModel):
    """Response after storing a case"""

    ok: bool
    message: str
    person_id: str
    embedding_id: int | None = None
    milvus_id: int | None = None


class SearchResult(BaseModel):
    """Result from a sighting search"""

    rank: int
    person_id: str
    first_name: str
    last_name: str
    similarity_score: float
    composite_score: float
    age_score: float
    gender_match: bool
    proximity_score: float
    metadata: dict[str, Any]


class SearchSightingResponse(BaseModel):
    """Response from searching a sighting against stored cases"""

    ok: bool
    matches_found: int
    threshold_decision: str  # "strong_match", "possible_match", "no_match"
    results: list[SearchResult]


# ============================================================================
# Data Transfer Objects (for Milvus storage)
# ============================================================================


@dataclass(slots=True)
class StoredCase:
    """Represents a case stored in Milvus"""

    milvus_id: int
    person_id: str
    embedding: list[float]
    is_indexed: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(slots=True)
class SightingMatch:
    """Represents a match between a sighting and stored case"""

    person_id: str
    full_name: str | None
    age: int | None
    gender: str | None
    location_name: str | None
    face_similarity: float  # 0.70 weight
    age_score: float  # 0.10 weight
    gender_match: bool  # 0.10 weight
    proximity_score: float  # 0.10 weight
    composite_score: float
    distance_metric: float | None = None  # L2 distance from Milvus


# ============================================================================
# Scoring Configuration
# ============================================================================


@dataclass(slots=True)
class ScoringWeights:
    """Weights for composite score calculation"""

    face_similarity: float = 0.70
    age_score: float = 0.10
    gender_weight: float = 0.10
    proximity_weight: float = 0.10

    def __post_init__(self) -> None:
        total = self.face_similarity + self.age_score + self.gender_weight + self.proximity_weight
        if total != 1.0:
            raise ValueError(f"Weights must sum to 1.0, got {total}")


@dataclass(slots=True)
class ThresholdDecision:
    """Threshold levels for matching decisions"""

    strong_match: float = 0.85
    possible_match_min: float = 0.65
    possible_match_max: float = 0.84
    no_match: float = 0.65  # Below 0.65 means no match


# ============================================================================
# Helper Functions for Scoring
# ============================================================================


def calculate_age_score(stored_age: int | None, sighting_age: int | None) -> float:
    """
    Calculate age similarity score (0.0 to 1.0)
    
    Spec:
    - 1.0 if age difference <= 2 years
    - 0.5 if age difference <= 5 years
    - 0.0 otherwise
    
    If age is unknown (None), return 0.0
    """
    if stored_age is None or sighting_age is None:
        return 0.0

    age_diff = abs(stored_age - sighting_age)
    if age_diff <= 2:
        return 1.0
    elif age_diff <= 5:
        return 0.5
    return 0.0


def calculate_gender_score(stored_gender: str | None, sighting_gender: str | None) -> tuple[bool, float]:
    """
    Calculate gender match score
    
    Spec:
    - 1.0 if genders match
    - 0.0 if no match
    
    Returns (is_match: bool, score: 0.0 or 1.0)
    Returns (True, 1.0) if either gender is unknown.
    """
    def normalize_gender(value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        if normalized in ("m", "male"):
            return "male"
        if normalized in ("f", "female"):
            return "female"
        if normalized in ("other", "nonbinary", "non-binary", "nb"):
            return "other"
        if normalized in ("unknown", "u", ""):
            return None
        return normalized

    stored = normalize_gender(stored_gender)
    sighting = normalize_gender(sighting_gender)

    # If either is unknown, assume possible match
    if stored is None or sighting is None:
        return (True, 1.0)

    match = stored == sighting
    return (match, 1.0 if match else 0.0)


def calculate_proximity_score(
    stored_lat: float | None,
    stored_lon: float | None,
    sighting_lat: float | None,
    sighting_lon: float | None,
) -> float:
    """
    Calculate proximity score based on geographic distance.
    
    Uses Haversine formula.
    
    Spec:
    - 1.0 if distance <= 5 km
    - 0.5 if distance <= 20 km
    - 0.0 otherwise
    
    If either location is unknown, return 0.0
    """
    if (stored_lat is None or stored_lon is None) or (sighting_lat is None or sighting_lon is None):
        return 0.0

    try:
        from haversine import haversine, Unit
        distance_km = haversine(
            (stored_lat, stored_lon),
            (sighting_lat, sighting_lon),
            unit=Unit.KILOMETERS
        )
        
        if distance_km <= 5:
            return 1.0
        elif distance_km <= 20:
            return 0.5
        return 0.0
    except Exception as exc:
        logger.warning(f"Proximity calculation failed: {exc}")
        return 0.0


def calculate_composite_score(
    face_similarity: float,
    age_score: float,
    gender_match: bool,
    proximity_score: float,
    weights: ScoringWeights | None = None,
) -> float:
    """
    Calculate weighted composite score
    """
    if weights is None:
        weights = ScoringWeights()

    gender_score = 1.0 if gender_match else 0.0

    composite = (
        weights.face_similarity * face_similarity
        + weights.age_score * age_score
        + weights.gender_weight * gender_score
        + weights.proximity_weight * proximity_score
    )

    return round(composite, 4)
