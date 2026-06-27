from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from uuid import UUID

from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from src.db.models import CaseMatch


def _to_uuid(value: str) -> UUID:
    """Convert a string to UUID, raising ValueError if invalid."""

    return UUID(str(value))


def _sync_database_url() -> str:
    """Build a synchronous SQLAlchemy URL for psycopg from DATABASE_URL."""

    url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/hope_in_pixels",
    )

    # Convert async driver URL to a sync psycopg URL.
    if url.startswith("postgresql+asyncpg://"):
        return url.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)

    # If user supplied plain postgres URL, default to psycopg.
    if url.startswith("postgresql://") and "+" not in url.split("://", 1)[0]:
        return url.replace("postgresql://", "postgresql+psycopg://", 1)

    return url


@lru_cache(maxsize=1)
def _session_factory() -> sessionmaker[Session]:
    """Singleton sync session factory for Pipeline C persistence (Flask route)."""

    engine = create_engine(
        _sync_database_url(),
        pool_pre_ping=True,
    )
    return sessionmaker(bind=engine, expire_on_commit=False)


@dataclass(frozen=True, slots=True)
class CaseMatchRecord:
    person_id: str
    sighting_id: str
    score: float
    status: str  # "pending" | "confirmed"


class CaseMatchService:
    """Persistence layer for Pipeline C case linking."""

    def create_case_match(self, record: CaseMatchRecord) -> str:
        """Insert a single case_matches row and return its id."""

        person_uuid = _to_uuid(record.person_id)

        SessionLocal = _session_factory()
        with SessionLocal() as session:
            try:
                row = CaseMatch(
                    person_id=person_uuid,
                    sighting_id=record.sighting_id,
                    score=float(record.score),
                    status=record.status,
                )
                session.add(row)
                session.commit()
                session.refresh(row)
                return str(row.id)
            except SQLAlchemyError:
                session.rollback()
                raise

    def create_case_matches(self, records: list[CaseMatchRecord]) -> list[str]:
        """Insert multiple case_matches rows and return their ids.

        Handles FK violations gracefully: if person_id does not exist in the
        persons table, the DB write is skipped and a warning is logged.
        Scoring and classification results are always returned regardless.
        """

        if not records:
            return []

        import logging
        _logger = logging.getLogger(__name__)

        SessionLocal = _session_factory()
        ids: list[str] = []
        with SessionLocal() as session:
            try:
                for record in records:
                    try:
                        person_uuid = _to_uuid(record.person_id)
                    except (ValueError, AttributeError) as exc:
                        _logger.warning(
                            f"Skipping case_match persistence: invalid person_id "
                            f"'{record.person_id}' — {exc}"
                        )
                        continue

                    row = CaseMatch(
                        person_id=person_uuid,
                        sighting_id=record.sighting_id,
                        score=float(record.score),
                        status=record.status,
                    )
                    session.add(row)
                    try:
                        session.flush()  # allocate PKs, detect FK violations early
                        ids.append(str(row.id))
                    except SQLAlchemyError as exc:
                        session.rollback()
                        _logger.warning(
                            f"Skipping case_match for person_id='{record.person_id}': "
                            f"DB error (person may not exist in persons table) — {exc}"
                        )
                        # Re-open clean transaction for remaining records
                        session.begin()

                session.commit()
                return ids
            except SQLAlchemyError as exc:
                session.rollback()
                _logger.error(f"case_matches batch commit failed: {exc}")
                return []
