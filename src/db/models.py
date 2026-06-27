"""PostgreSQL/PostGIS models for the unified persons schema."""

from __future__ import annotations

import uuid
from datetime import datetime

from geoalchemy2 import Geography
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


RecordTypeEnum = Enum("missing", "found", name="record_type_enum")
GenderEnum = Enum("male", "female", "other", "unknown", name="gender_enum")
StatusEnum = Enum("open", "matched", "closed", name="case_status_enum")
LocationTypeEnum = Enum("last_seen", "found", "sighting", name="location_type_enum")
MarkTypeEnum = Enum(
    "scar",
    "burn",
    "tattoo",
    "birthmark",
    "mole",
    "other",
    name="mark_type_enum",
)
MatchStatusEnum = Enum("pending", "confirmed", "rejected", name="match_status_enum")


class Person(Base):
    __tablename__ = "persons"
    __table_args__ = (
        Index("idx_persons_record_type", "record_type"),
        Index("idx_persons_status", "status"),
    )

    person_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    record_type = Column(RecordTypeEnum, nullable=False)
    full_name = Column(Text, nullable=True)
    gender = Column(GenderEnum, nullable=True)
    reported_age = Column(Integer, nullable=True)
    predicted_age = Column(Integer, nullable=True)
    age_confidence = Column(Float, nullable=True)
    predicted_gender = Column(Text, nullable=True)
    predicted_ethnicity = Column(Text, nullable=True)
    skin_tone = Column(Text, nullable=True)
    height_cm = Column(Integer, nullable=True)
    weight_kg = Column(Integer, nullable=True)
    image_path = Column(Text, nullable=True)
    thumbnail_path = Column(Text, nullable=True)
    embedding_id = Column(UUID(as_uuid=True), nullable=True)
    reporter_name = Column(Text, nullable=True)
    reporter_contact = Column(Text, nullable=True)
    date_of_upload = Column(DateTime(timezone=True), server_default=func.now())
    date_of_incident = Column(Date, nullable=True)
    status = Column(StatusEnum, nullable=False, server_default="open")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=datetime.utcnow,
    )

    locations = relationship("Location", back_populates="person", cascade="all, delete-orphan")
    scars_marks = relationship("ScarMark", back_populates="person", cascade="all, delete-orphan")


class Location(Base):
    __tablename__ = "locations"
    __table_args__ = (
        Index("idx_locations_person_id", "person_id"),
        Index("idx_locations_type", "location_type"),
    )

    location_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    person_id = Column(UUID(as_uuid=True), ForeignKey("persons.person_id"), nullable=False)
    location_type = Column(LocationTypeEnum, nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    geog = Column(Geography(geometry_type="POINT", srid=4326), nullable=True)
    address = Column(Text, nullable=True)
    city = Column(Text, nullable=True)
    state = Column(Text, nullable=True)
    country = Column(Text, nullable=True)
    recorded_at = Column(DateTime(timezone=True), server_default=func.now())

    person = relationship("Person", back_populates="locations")


class ScarMark(Base):
    __tablename__ = "scars_marks"
    __table_args__ = (Index("idx_scars_marks_person_id", "person_id"),)

    mark_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    person_id = Column(UUID(as_uuid=True), ForeignKey("persons.person_id"), nullable=False)
    mark_type = Column(MarkTypeEnum, nullable=False)
    body_location = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    detected_automatically = Column(Boolean, nullable=False, server_default="false")
    detection_confidence = Column(Float, nullable=True)
    clip_embedding_id = Column(UUID(as_uuid=True), nullable=True)

    person = relationship("Person", back_populates="scars_marks")


class MatchResult(Base):
    __tablename__ = "match_results"
    __table_args__ = (
        Index("idx_match_results_status", "match_status"),
        Index("idx_match_results_missing", "missing_person_id"),
        Index("idx_match_results_found", "found_person_id"),
    )

    match_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    missing_person_id = Column(UUID(as_uuid=True), ForeignKey("persons.person_id"), nullable=False)
    found_person_id = Column(UUID(as_uuid=True), ForeignKey("persons.person_id"), nullable=False)
    face_similarity = Column(Float, nullable=True)
    age_score = Column(Float, nullable=True)
    location_distance_km = Column(Float, nullable=True)
    location_score = Column(Float, nullable=True)
    final_score = Column(Float, nullable=True)
    reviewed_by = Column(Text, nullable=True)
    match_status = Column(MatchStatusEnum, nullable=False, server_default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    missing_person = relationship(
        "Person",
        foreign_keys=[missing_person_id],
        primaryjoin="Person.person_id==MatchResult.missing_person_id",
    )
    found_person = relationship(
        "Person",
        foreign_keys=[found_person_id],
        primaryjoin="Person.person_id==MatchResult.found_person_id",
    )


class CaseMatch(Base):
    """Pipeline C: Links an incoming sighting to a person match decision."""

    __tablename__ = "case_matches"
    __table_args__ = (
        Index("idx_case_matches_person", "person_id"),
        Index("idx_case_matches_sighting", "sighting_id"),
        Index("idx_case_matches_status", "status"),
        Index("idx_case_matches_created_at", "created_at"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # person_id is expected to be the UUID of an existing record in persons.
    person_id = Column(UUID(as_uuid=True), ForeignKey("persons.person_id"), nullable=False)
    # sighting_id is an external identifier for the sighting/camera/report that triggered search.
    sighting_id = Column(Text, nullable=False)
    score = Column(Float, nullable=False)
    status = Column(MatchStatusEnum, nullable=False, server_default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    person = relationship("Person")
