"""Pydantic schemas for the PostgreSQL/PostGIS persons schema."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class PersonCreate(BaseModel):
    record_type: str
    full_name: Optional[str] = None
    gender: Optional[str] = None
    reported_age: Optional[int] = None
    predicted_age: Optional[int] = None
    age_confidence: Optional[float] = None
    predicted_gender: Optional[str] = None
    predicted_ethnicity: Optional[str] = None
    skin_tone: Optional[str] = None
    height_cm: Optional[int] = None
    weight_kg: Optional[int] = None
    image_path: Optional[str] = None
    thumbnail_path: Optional[str] = None
    embedding_id: Optional[UUID] = None
    reporter_name: Optional[str] = None
    reporter_contact: Optional[str] = None
    date_of_upload: Optional[datetime] = None
    date_of_incident: Optional[date] = None
    status: Optional[str] = None


class PersonOut(BaseModel):
    person_id: UUID
    record_type: str
    full_name: Optional[str]
    gender: Optional[str]
    reported_age: Optional[int]
    predicted_age: Optional[int]
    age_confidence: Optional[float]
    predicted_gender: Optional[str]
    predicted_ethnicity: Optional[str]
    skin_tone: Optional[str]
    height_cm: Optional[int]
    weight_kg: Optional[int]
    image_path: Optional[str]
    thumbnail_path: Optional[str]
    embedding_id: Optional[UUID]
    reporter_name: Optional[str]
    reporter_contact: Optional[str]
    date_of_upload: Optional[datetime]
    date_of_incident: Optional[date]
    status: Optional[str]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    model_config = {"from_attributes": True}


class LocationCreate(BaseModel):
    person_id: UUID
    location_type: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    recorded_at: Optional[datetime] = None


class LocationOut(BaseModel):
    location_id: UUID
    person_id: UUID
    location_type: str
    latitude: Optional[float]
    longitude: Optional[float]
    address: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    recorded_at: Optional[datetime]

    model_config = {"from_attributes": True}


class ScarMarkCreate(BaseModel):
    person_id: UUID
    mark_type: str
    body_location: Optional[str] = None
    description: Optional[str] = None
    detected_automatically: bool = False
    detection_confidence: Optional[float] = None
    clip_embedding_id: Optional[UUID] = None


class ScarMarkOut(BaseModel):
    mark_id: UUID
    person_id: UUID
    mark_type: str
    body_location: Optional[str]
    description: Optional[str]
    detected_automatically: bool
    detection_confidence: Optional[float]
    clip_embedding_id: Optional[UUID]

    model_config = {"from_attributes": True}


class MatchResultCreate(BaseModel):
    missing_person_id: UUID
    found_person_id: UUID
    face_similarity: Optional[float] = None
    age_score: Optional[float] = None
    location_distance_km: Optional[float] = None
    location_score: Optional[float] = None
    final_score: Optional[float] = None
    reviewed_by: Optional[str] = None
    match_status: Optional[str] = Field(default=None)


class MatchResultOut(BaseModel):
    match_id: UUID
    missing_person_id: UUID
    found_person_id: UUID
    face_similarity: Optional[float]
    age_score: Optional[float]
    location_distance_km: Optional[float]
    location_score: Optional[float]
    final_score: Optional[float]
    reviewed_by: Optional[str]
    match_status: Optional[str]
    created_at: Optional[datetime]

    model_config = {"from_attributes": True}
