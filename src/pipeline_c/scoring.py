from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping


DEFAULT_FACE_WEIGHT = 0.70
DEFAULT_AGE_WEIGHT = 0.10
DEFAULT_GENDER_WEIGHT = 0.10
DEFAULT_PROXIMITY_WEIGHT = 0.10


@dataclass(frozen=True, slots=True)
class ScoreBreakdown:
    """Score components used by Pipeline C."""

    face_similarity: float
    age_score: float
    gender_score: float
    proximity_score: float
    distance_km: float | None
    final_score: float


def _clamp01(value: float) -> float:
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance using the haversine formula."""

    # Earth radius in kilometers.
    r = 6371.0

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return r * c


def compute_age_score(candidate_age: int | None, input_age: int | None) -> float:
    """Age scoring rule.

    - 1.0 if diff <= 2
    - 0.5 if diff <= 5
    - 0.0 otherwise

    If either age is missing, returns 0.0.
    """

    if candidate_age is None or input_age is None:
        return 0.0

    diff = abs(int(candidate_age) - int(input_age))
    if diff <= 2:
        return 1.0
    if diff <= 5:
        return 0.5
    return 0.0


def _normalize_gender(value: str | None) -> str | None:
    if value is None:
        return None

    normalized = value.strip().lower()
    if not normalized:
        return None

    if normalized in ("m", "male"):
        return "male"
    if normalized in ("f", "female"):
        return "female"
    if normalized in ("other", "nonbinary", "non-binary", "nb"):
        return "other"
    if normalized in ("unknown", "u"):
        return None

    return normalized


def compute_gender_score(candidate_gender: str | None, input_gender: str | None) -> float:
    """Gender scoring rule.

    Spec:
    - 1.0 if normalized genders match
    - 0.0 otherwise

    If either gender is missing/unknown, returns 0.0.
    """

    a = _normalize_gender(candidate_gender)
    b = _normalize_gender(input_gender)

    if a is None or b is None:
        return 0.0

    return 1.0 if a == b else 0.0


def compute_proximity_score(
    candidate_lat: float | None,
    candidate_lng: float | None,
    input_lat: float | None,
    input_lng: float | None,
) -> tuple[float, float | None]:
    """Proximity scoring rule using haversine distance.

    - distance <= 5 km  -> 1.0
    - distance <= 20 km -> 0.5
    - else              -> 0.0

    If any coordinate is missing, returns (0.0, None).
    """

    if (
        candidate_lat is None
        or candidate_lng is None
        or input_lat is None
        or input_lng is None
    ):
        return 0.0, None

    try:
        distance_km = haversine_distance_km(
            float(candidate_lat),
            float(candidate_lng),
            float(input_lat),
            float(input_lng),
        )
    except (TypeError, ValueError):
        return 0.0, None

    if distance_km <= 5.0:
        return 1.0, distance_km
    if distance_km <= 20.0:
        return 0.5, distance_km
    return 0.0, distance_km


def compute_final_score(
    face_similarity: float,
    age_score: float,
    gender_score: float,
    proximity_score: float,
    *,
    face_weight: float = DEFAULT_FACE_WEIGHT,
    age_weight: float = DEFAULT_AGE_WEIGHT,
    gender_weight: float = DEFAULT_GENDER_WEIGHT,
    proximity_weight: float = DEFAULT_PROXIMITY_WEIGHT,
) -> float:
    """Composite scoring engine."""

    face_similarity = _clamp01(float(face_similarity))

    score = (
        face_weight * face_similarity
        + age_weight * float(age_score)
        + gender_weight * float(gender_score)
        + proximity_weight * float(proximity_score)
    )

    # Keep consistent frontend behavior (stable decimals).
    return round(score, 4)


def _get_number(payload: Mapping[str, Any], *keys: str) -> float | None:
    for key in keys:
        if key in payload and payload[key] is not None:
            try:
                return float(payload[key])
            except (TypeError, ValueError):
                return None
    return None


def _get_int(payload: Mapping[str, Any], *keys: str) -> int | None:
    for key in keys:
        if key in payload and payload[key] is not None:
            try:
                return int(payload[key])
            except (TypeError, ValueError):
                return None
    return None


def _get_str(payload: Mapping[str, Any], *keys: str) -> str | None:
    for key in keys:
        if key in payload and payload[key] is not None:
            value = payload[key]
            if isinstance(value, str):
                return value
            return str(value)
    return None


def score_candidate(candidate: Mapping[str, Any], input_metadata: Mapping[str, Any]) -> ScoreBreakdown:
    """Compute Pipeline C score breakdown for a single raw candidate.

    Expected candidate keys (flexible):
    - person_id: str
    - face_similarity: float
    - age: int
    - gender: str
    - lat/lng OR latitude/longitude: float

    Expected input_metadata keys (flexible):
    - age: int
    - gender: str
    - lat/lng OR latitude/longitude: float

    Missing optional fields are handled safely and result in partial scoring.
    """

    face_similarity = float(candidate.get("face_similarity") or 0.0)

    candidate_age = _get_int(candidate, "age")
    input_age = _get_int(input_metadata, "age")
    age_score = compute_age_score(candidate_age, input_age)

    candidate_gender = _get_str(candidate, "gender")
    input_gender = _get_str(input_metadata, "gender")
    gender_score = compute_gender_score(candidate_gender, input_gender)

    candidate_lat = _get_number(candidate, "lat", "latitude")
    candidate_lng = _get_number(candidate, "lng", "lon", "longitude")
    input_lat = _get_number(input_metadata, "lat", "latitude")
    input_lng = _get_number(input_metadata, "lng", "lon", "longitude")

    proximity_score, distance_km = compute_proximity_score(
        candidate_lat,
        candidate_lng,
        input_lat,
        input_lng,
    )

    final_score = compute_final_score(
        face_similarity=face_similarity,
        age_score=age_score,
        gender_score=gender_score,
        proximity_score=proximity_score,
    )

    return ScoreBreakdown(
        face_similarity=round(_clamp01(face_similarity), 4),
        age_score=round(age_score, 4),
        gender_score=round(gender_score, 4),
        proximity_score=round(proximity_score, 4),
        distance_km=round(distance_km, 3) if distance_km is not None else None,
        final_score=final_score,
    )
