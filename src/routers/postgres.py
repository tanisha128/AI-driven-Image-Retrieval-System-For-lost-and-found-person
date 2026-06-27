"""PostgreSQL CRUD endpoints for persons, locations, scars_marks, and match_results."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from geoalchemy2 import WKTElement
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from src.db.models import CaseMatch, Location, MatchResult, Person, ScarMark
from src.db.schemas import (
    LocationCreate,
    LocationOut,
    MatchResultCreate,
    MatchResultOut,
    PersonCreate,
    PersonOut,
    ScarMarkCreate,
    ScarMarkOut,
)
from src.db.session import get_db

router = APIRouter(prefix="/api/postgres", tags=["postgres"])


# ─── GET /api/postgres/persons ────────────────────────────────────────────────

@router.get("/persons", tags=["persons"])
async def list_persons(
    record_type: str | None = Query(default=None, description="'missing' or 'found'"),
    status: str | None = Query(default=None, description="open|matched|closed"),
    search: str | None = Query(default=None, description="Search by full_name"),
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """List persons with optional filters: record_type, status, search, limit, offset."""
    query = select(Person).order_by(Person.created_at.desc())
    count_q = select(func.count(Person.person_id))

    if record_type:
        query = query.where(Person.record_type == record_type)
        count_q = count_q.where(Person.record_type == record_type)
    if status:
        query = query.where(Person.status == status)
        count_q = count_q.where(Person.status == status)
    if search:
        query = query.where(Person.full_name.ilike(f"%{search}%"))
        count_q = count_q.where(Person.full_name.ilike(f"%{search}%"))

    total = (await db.execute(count_q)).scalar() or 0
    persons = (await db.execute(query.limit(limit).offset(offset))).scalars().all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "persons": [
            {
                "person_id": str(p.person_id),
                "record_type": p.record_type,
                "full_name": p.full_name or "Unknown",
                "reported_age": p.reported_age,
                "gender": p.gender,
                "status": p.status,
                "date_of_incident": p.date_of_incident.isoformat() if p.date_of_incident else None,
                "date_of_upload": p.date_of_upload.isoformat() if p.date_of_upload else None,
                "created_at": p.created_at.isoformat() if p.created_at else None,
                "image_path": p.image_path,
            }
            for p in persons
        ],
    }


# ─── GET /api/postgres/persons/{person_id} ────────────────────────────────────

@router.get("/persons/{person_id}", tags=["persons"])
async def get_person(person_id: str, db: AsyncSession = Depends(get_db)):
    """Get a single person by UUID including locations and recent case_matches."""
    try:
        pid = UUID(person_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid person_id UUID")

    person = await db.get(Person, pid)
    if person is None:
        raise HTTPException(status_code=404, detail=f"Person {person_id} not found")

    locations = (
        await db.execute(select(Location).where(Location.person_id == pid))
    ).scalars().all()

    matches = (
        await db.execute(
            select(CaseMatch)
            .where(CaseMatch.person_id == pid)
            .order_by(CaseMatch.created_at.desc())
            .limit(5)
        )
    ).scalars().all()

    return {
        "person_id": str(person.person_id),
        "record_type": person.record_type,
        "full_name": person.full_name or "Unknown",
        "reported_age": person.reported_age,
        "gender": person.gender,
        "status": person.status,
        "date_of_incident": person.date_of_incident.isoformat() if person.date_of_incident else None,
        "date_of_upload": person.date_of_upload.isoformat() if person.date_of_upload else None,
        "created_at": person.created_at.isoformat() if person.created_at else None,
        "image_path": person.image_path,
        "embedding_id": str(person.embedding_id) if person.embedding_id else None,
        "reporter_name": person.reporter_name,
        "reporter_contact": person.reporter_contact,
        "locations": [
            {
                "location_id": str(loc.location_id),
                "location_type": loc.location_type,
                "latitude": loc.latitude,
                "longitude": loc.longitude,
                "address": loc.address,
                "city": loc.city,
                "state": loc.state,
                "country": loc.country,
            }
            for loc in locations
        ],
        "recent_matches": [
            {
                "match_id": str(m.id),
                "sighting_id": m.sighting_id,
                "score": float(m.score),
                "status": m.status,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in matches
        ],
    }


# ─── PATCH /api/postgres/persons/{person_id}/status ──────────────────────────

@router.patch("/persons/{person_id}/status", tags=["persons"])
async def update_person_status(
    person_id: str,
    new_status: str = Query(..., description="open | matched | closed"),
    db: AsyncSession = Depends(get_db),
):
    """Update a person's case status."""
    valid = {"open", "matched", "closed"}
    if new_status not in valid:
        raise HTTPException(400, detail=f"status must be one of: {valid}")
    try:
        pid = UUID(person_id)
    except ValueError:
        raise HTTPException(400, detail="Invalid person_id UUID")

    async with db.begin():
        person = await db.get(Person, pid)
        if person is None:
            raise HTTPException(404, detail=f"Person {person_id} not found")
        person.status = new_status

    return {"person_id": person_id, "status": new_status, "updated": True}


# ─── POST /api/postgres/persons ───────────────────────────────────────────────

@router.post("/persons", response_model=PersonOut, status_code=201)
async def create_person(payload: PersonCreate, db: AsyncSession = Depends(get_db)) -> Person:
    person = Person(**payload.model_dump(exclude_unset=True))
    db.add(person)
    await db.commit()
    await db.refresh(person)
    return person


@router.post("/locations", response_model=LocationOut, status_code=201)
async def create_location(payload: LocationCreate, db: AsyncSession = Depends(get_db)) -> Location:
    data = payload.model_dump(exclude_unset=True)
    lat, lon = data.get("latitude"), data.get("longitude")
    if lat is not None and lon is not None:
        data["geog"] = WKTElement(f"POINT({lon} {lat})", srid=4326)
    location = Location(**data)
    db.add(location)
    await db.commit()
    await db.refresh(location)
    return location


@router.post("/scars-marks", response_model=ScarMarkOut, status_code=201)
async def create_scar_mark(payload: ScarMarkCreate, db: AsyncSession = Depends(get_db)) -> ScarMark:
    mark = ScarMark(**payload.model_dump(exclude_unset=True))
    db.add(mark)
    await db.commit()
    await db.refresh(mark)
    return mark


@router.post("/match-results", response_model=MatchResultOut, status_code=201)
async def create_match_result(payload: MatchResultCreate, db: AsyncSession = Depends(get_db)) -> MatchResult:
    result = MatchResult(**payload.model_dump(exclude_unset=True))
    db.add(result)
    await db.commit()
    await db.refresh(result)
    return result
