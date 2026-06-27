"""
Import pipeline dataset CSV + images into production tables and vector index.

Default behavior:
- imports only `missing` records from dataset/persons.csv
- stores person + location in PostgreSQL
- generates SFace embedding from primary image and stores it in ChromaDB

Usage:
  python scripts/import_pipeline_dataset.py
  python scripts/import_pipeline_dataset.py --record-type all
  python scripts/import_pipeline_dataset.py --limit 100
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import logging
import sys
from dataclasses import dataclass
from datetime import date as dt_date
from pathlib import Path
from typing import Any

from sqlalchemy import select

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.db.models import Location, Person  # noqa: E402
from src.db.session import AsyncSessionLocal, init_db  # noqa: E402
from src.face_recognition import recognize_face_from_raw  # noqa: E402
from src.services.chroma_service import ChromaService  # noqa: E402

log = logging.getLogger("import_pipeline_dataset")

DATASET_DIR = ROOT / "dataset"
PERSONS_CSV = DATASET_DIR / "persons.csv"
IMAGES_CSV = DATASET_DIR / "images.csv"
LOCATIONS_CSV = DATASET_DIR / "locations.csv"
LFW_DIR = DATASET_DIR / "lfw"


@dataclass(slots=True)
class ImportStats:
    scanned: int = 0
    created_persons: int = 0
    created_vectors: int = 0
    skipped_existing: int = 0
    skipped_no_image: int = 0
    skipped_no_face: int = 0
    errors: int = 0


def parse_int(raw: str | None) -> int | None:
    if raw is None or raw == "":
        return None
    try:
        return int(float(raw))
    except ValueError:
        return None


def parse_float(raw: str | None) -> float | None:
    if raw is None or raw == "":
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def parse_date(raw: str | None) -> dt_date | None:
    if raw is None or raw == "":
        return None
    try:
        return dt_date.fromisoformat(raw)
    except ValueError:
        return None


def normalize_gender(raw: str | None) -> str | None:
    if raw is None:
        return None
    value = raw.strip().lower()
    if value in {"m", "male"}:
        return "male"
    if value in {"f", "female"}:
        return "female"
    if value in {"other", "nonbinary", "non-binary", "nb"}:
        return "other"
    return "unknown"


def resolve_image_path(image_path_csv: str) -> Path:
    """
    Convert Kaggle-style path to local dataset path.
    Example:
      /kaggle/working/lfw/lfw/AJ_Cook/AJ_Cook_0001.jpg
      -> dataset/lfw/AJ_Cook/AJ_Cook_0001.jpg
    """
    parts = Path(image_path_csv).parts
    lowered = [p.lower() for p in parts]
    if "lfw" in lowered:
        # use last "lfw" segment as anchor
        idx = len(lowered) - 1 - lowered[::-1].index("lfw")
        relative = Path(*parts[idx + 1 :])
        return LFW_DIR / relative
    # fallback: keep tail two segments
    return LFW_DIR / Path(*parts[-2:])


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


async def run_import(record_type: str, limit: int | None, skip_existing: bool) -> ImportStats:
    stats = ImportStats()

    if not PERSONS_CSV.exists() or not IMAGES_CSV.exists():
        raise FileNotFoundError("Dataset CSV files not found under ./dataset")

    log.info("Initializing PostgreSQL schema ...")
    await init_db()

    log.info("Loading CSV files ...")
    people_rows = load_csv(PERSONS_CSV)
    image_rows = load_csv(IMAGES_CSV)
    location_rows = load_csv(LOCATIONS_CSV) if LOCATIONS_CSV.exists() else []

    primary_image_by_person_id: dict[str, dict[str, str]] = {}
    for row in image_rows:
        if (row.get("is_primary") or "").strip().lower() == "true":
            primary_image_by_person_id[str(row["person_id"])] = row

    location_by_person_id: dict[str, dict[str, str]] = {}
    for row in location_rows:
        pid = str(row["person_id"])
        # keep first row per person (dataset already has one main last_seen in most rows)
        if pid not in location_by_person_id:
            location_by_person_id[pid] = row

    chroma = ChromaService()
    chroma.create_collection(force=False)

    async with AsyncSessionLocal() as db:
        existing_rows = (
            await db.execute(select(Person.full_name, Person.record_type))
        ).all()
        existing_keys = {
            ((full_name or "").strip().lower(), str(rec_type))
            for full_name, rec_type in existing_rows
        }
        # close implicit read transaction before per-row writes
        await db.rollback()

        for row in people_rows:
            row_record_type = (row.get("record_type") or "").strip().lower()
            if record_type != "all" and row_record_type != record_type:
                continue

            stats.scanned += 1
            if limit is not None and stats.scanned > limit:
                break

            full_name = (row.get("full_name") or "").strip()
            dedupe_key = (full_name.lower(), row_record_type)
            if skip_existing and dedupe_key in existing_keys:
                stats.skipped_existing += 1
                continue

            csv_person_id = str(row.get("person_id") or "")
            image_row = primary_image_by_person_id.get(csv_person_id)
            if image_row is None:
                stats.skipped_no_image += 1
                continue

            image_path = resolve_image_path(image_row["image_path"])
            if not image_path.exists():
                stats.skipped_no_image += 1
                continue

            embedding: list[float] | None = None
            if row_record_type == "missing":
                raw = image_path.read_bytes()
                recog = recognize_face_from_raw(raw, image_path.name)
                if recog.best_face is None:
                    stats.skipped_no_face += 1
                    continue
                embedding = recog.best_face.feature

            try:
                person = Person(
                    record_type="missing" if row_record_type == "missing" else "found",
                    full_name=full_name or None,
                    gender=normalize_gender(row.get("gender")),
                    reported_age=parse_int(row.get("reported_age")),
                    predicted_age=parse_int(row.get("predicted_age")),
                    age_confidence=parse_float(row.get("age_confidence")),
                    skin_tone=(row.get("skin_tone") or None),
                    height_cm=parse_int(row.get("height_cm")),
                    weight_kg=parse_int(row.get("weight_kg")),
                    reporter_name=(row.get("reporter_name") or None),
                    date_of_incident=parse_date(row.get("date_of_incident")),
                    image_path=str(image_path),
                    status="open",
                )
                db.add(person)
                await db.flush()

                loc = location_by_person_id.get(csv_person_id)
                if loc:
                    db.add(
                        Location(
                            person_id=person.person_id,
                            location_type="last_seen" if row_record_type == "missing" else "found",
                            latitude=parse_float(loc.get("latitude")),
                            longitude=parse_float(loc.get("longitude")),
                            address=loc.get("area_name") or None,
                            city=loc.get("city") or None,
                            state=loc.get("state") or None,
                            country=loc.get("country") or None,
                        )
                    )

                await db.commit()

                stats.created_persons += 1
                existing_keys.add(dedupe_key)

                if row_record_type == "missing" and embedding is not None:
                    chroma.insert_case(
                        person_id=str(person.person_id),
                        embedding=embedding,
                        source_type="CASE",
                        is_active=True,
                        gender=normalize_gender(row.get("gender")),
                        age=parse_int(row.get("reported_age")),
                        latitude=parse_float(location_by_person_id.get(csv_person_id, {}).get("latitude")),
                        longitude=parse_float(location_by_person_id.get(csv_person_id, {}).get("longitude")),
                        date_of_incident_iso=row.get("date_of_incident") or None,
                    )
                    stats.created_vectors += 1

            except Exception as exc:
                await db.rollback()
                stats.errors += 1
                log.exception("Failed to import row person_id=%s name=%s: %s", csv_person_id, full_name, exc)

    return stats


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Import pipeline dataset into PostgreSQL + Chroma")
    parser.add_argument(
        "--record-type",
        choices=["missing", "found", "all"],
        default="missing",
        help="Which records to import (default: missing)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Import only first N filtered rows",
    )
    parser.add_argument(
        "--no-skip-existing",
        action="store_true",
        help="Do not skip existing name+record_type rows",
    )
    return parser


async def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    args = build_parser().parse_args()

    stats = await run_import(
        record_type=args.record_type,
        limit=args.limit,
        skip_existing=not args.no_skip_existing,
    )

    print("")
    print("=" * 72)
    print("Pipeline Import Summary")
    print("=" * 72)
    print(f"Scanned rows:         {stats.scanned}")
    print(f"Created persons:      {stats.created_persons}")
    print(f"Created vectors:      {stats.created_vectors}")
    print(f"Skipped existing:     {stats.skipped_existing}")
    print(f"Skipped (no image):   {stats.skipped_no_image}")
    print(f"Skipped (no face):    {stats.skipped_no_face}")
    print(f"Errors:               {stats.errors}")
    print("=" * 72)
    return 0 if stats.errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
