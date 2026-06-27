"""
=============================================================================
LFW Dataset Ingestion Pipeline
=============================================================================
PURPOSE:
  1. Extract lfw.tgz → dataset/lfw/
  2. Load persons.csv, locations.csv, scars_marks.csv → PostgreSQL
  3. Generate face embeddings (DeepFace/ArcFace) for every image in images.csv
  4. Insert embeddings → ChromaDB collection: "missing_person_embeddings"
  5. Write match_results.csv (cross-person similarity pairs)

USAGE:
  python scripts/ingest_lfw_dataset.py [--limit N] [--skip-extract] [--skip-db] [--skip-chroma]

FLAGS:
  --limit N       Only process first N images (useful for testing, default=all)
  --skip-extract  Skip extracting lfw.tgz (if already done)
  --skip-db       Skip PostgreSQL CSV loading
  --skip-chroma   Skip ChromaDB embedding ingestion

REQUIREMENTS:
  pip install deepface tf-keras pandas sqlalchemy asyncpg chromadb psycopg2-binary tqdm
=============================================================================
"""

from __future__ import annotations

import argparse
import csv
import logging
import os
import sys
import tarfile
import time
from pathlib import Path

# ─── project root on sys.path ────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("ingest_lfw")

# ─── paths ───────────────────────────────────────────────────────────────────
DATASET_DIR   = ROOT / "dataset"
LFW_TGZ       = DATASET_DIR / "lfw.tgz"
LFW_EXTRACT   = DATASET_DIR / "lfw"           # images land at dataset/lfw/<Name>/<Name>_0001.jpg
PERSONS_CSV   = DATASET_DIR / "persons.csv"
IMAGES_CSV    = DATASET_DIR / "images.csv"
LOCATIONS_CSV = DATASET_DIR / "locations.csv"
SCARS_CSV     = DATASET_DIR / "scars_marks.csv"
MATCH_CSV     = DATASET_DIR / "match_results.csv"

CHROMA_PATH       = ROOT / "volumes" / "chroma"
CHROMA_COLLECTION = "missing_person_embeddings"   # new dedicated LFW collection

# ─── helpers ─────────────────────────────────────────────────────────────────

def resolve_image_path(kaggle_path: str) -> Path:
    """
    Convert Kaggle-style path  →  local path under dataset/lfw/
    Input:  /kaggle/working/lfw/lfw/AJ_Cook/AJ_Cook_0001.jpg
    Output: dataset/lfw/AJ_Cook/AJ_Cook_0001.jpg
    """
    # strip the Kaggle prefix and the duplicate 'lfw' segment
    parts = Path(kaggle_path).parts
    # find the last 'lfw' occurrence that precedes person folder
    try:
        lfw_idx = len(parts) - 1 - parts[::-1].index("lfw")
        rel = Path(*parts[lfw_idx + 1:])
    except ValueError:
        rel = Path(*parts[-2:])   # fallback: last 2 segments
    return LFW_EXTRACT / rel


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 1 — Extract LFW archive
# ═══════════════════════════════════════════════════════════════════════════════

def extract_lfw():
    if not LFW_TGZ.exists():
        log.error(f"Archive not found: {LFW_TGZ}")
        sys.exit(1)

    log.info(f"Extracting {LFW_TGZ.name} → {LFW_EXTRACT} …")
    LFW_EXTRACT.mkdir(parents=True, exist_ok=True)

    with tarfile.open(LFW_TGZ, "r:gz") as tar:
        members = tar.getmembers()
        log.info(f"  Archive contains {len(members):,} entries")

        # Strip leading path component so images land at LFW_EXTRACT/<name>/<img>
        for i, member in enumerate(members):
            # original path: lfw/<Name>/<Name>_0001.jpg  OR  lfw/lfw/<Name>/…
            parts = Path(member.name).parts
            # find where person folder starts (skip 'lfw' prefix segments)
            non_lfw = [p for p in parts if p.lower() != "lfw"]
            if len(non_lfw) >= 2:
                new_name = str(Path(*non_lfw))
                member.name = new_name
            tar.extract(member, path=LFW_EXTRACT, set_attrs=False)

            if (i + 1) % 1000 == 0:
                log.info(f"  Extracted {i+1:,}/{len(members):,} …")

    # Count extracted images
    imgs = list(LFW_EXTRACT.rglob("*.jpg"))
    log.info(f"✅ Extraction done — {len(imgs):,} JPEG images in {LFW_EXTRACT}")


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 2 — Load CSVs → PostgreSQL
# ═══════════════════════════════════════════════════════════════════════════════

def load_postgres():
    """Load persons, locations, scars_marks from CSV into PostgreSQL."""
    try:
        import psycopg2
    except ImportError:
        log.error("psycopg2 not installed. Run: pip install psycopg2-binary")
        sys.exit(1)

    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")

    db_url = os.getenv("DATABASE_URL", "")
    # Convert asyncpg URL → psycopg2
    conn_str = db_url.replace("postgresql+asyncpg://", "postgresql://")

    log.info(f"Connecting to PostgreSQL: {conn_str[:40]}…")
    try:
        conn = psycopg2.connect(conn_str)
    except Exception as e:
        log.error(f"Cannot connect to PostgreSQL: {e}")
        log.warning("Skipping PostgreSQL load — continuing with ChromaDB only")
        return {}

    cur = conn.cursor()

    # ── Create tables if they don't exist (simplified schema for CSV data) ──
    cur.execute("""
        CREATE TABLE IF NOT EXISTS lfw_persons (
            csv_person_id   INTEGER PRIMARY KEY,
            full_name       TEXT,
            gender          TEXT,
            predicted_age   INTEGER,
            reported_age    INTEGER,
            age_confidence  FLOAT,
            record_type     TEXT,
            status          TEXT,
            skin_tone       TEXT,
            height_cm       FLOAT,
            weight_kg       FLOAT,
            reporter_name   TEXT,
            date_of_incident DATE,
            date_of_upload   DATE,
            created_at       DATE
        );

        CREATE TABLE IF NOT EXISTS lfw_images (
            image_id        INTEGER PRIMARY KEY,
            person_id       INTEGER REFERENCES lfw_persons(csv_person_id),
            image_path      TEXT,
            is_primary      BOOLEAN,
            source          TEXT,
            embedding_id    TEXT
        );

        CREATE TABLE IF NOT EXISTS lfw_locations (
            location_id     INTEGER PRIMARY KEY,
            person_id       INTEGER REFERENCES lfw_persons(csv_person_id),
            area_name       TEXT,
            location_type   TEXT,
            latitude        FLOAT,
            longitude       FLOAT,
            city            TEXT,
            state           TEXT,
            country         TEXT,
            recorded_at     DATE
        );
    """)
    conn.commit()

    # ── Load persons.csv ──
    log.info("Loading persons.csv …")
    with open(PERSONS_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    inserted = 0
    skipped = 0
    for row in rows:
        try:
            cur.execute("""
                INSERT INTO lfw_persons
                    (csv_person_id, full_name, gender, predicted_age, reported_age,
                     age_confidence, record_type, status, skin_tone,
                     height_cm, weight_kg, reporter_name,
                     date_of_incident, date_of_upload, created_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (csv_person_id) DO NOTHING
            """, (
                int(row["person_id"]),
                row.get("full_name") or None,
                row.get("gender") or None,
                int(row["predicted_age"]) if row.get("predicted_age") else None,
                int(row["reported_age"]) if row.get("reported_age") else None,
                float(row["age_confidence"]) if row.get("age_confidence") else None,
                row.get("record_type") or None,
                row.get("status") or None,
                row.get("skin_tone") or None,
                float(row["height_cm"]) if row.get("height_cm") else None,
                float(row["weight_kg"]) if row.get("weight_kg") else None,
                row.get("reporter_name") or None,
                row.get("date_of_incident") or None,
                row.get("date_of_upload") or None,
                row.get("created_at") or None,
            ))
            inserted += 1
        except Exception as e:
            skipped += 1
            log.debug(f"  Skip person {row.get('person_id')}: {e}")

    conn.commit()
    log.info(f"  Persons: {inserted} inserted, {skipped} skipped")

    # ── Load locations.csv ──
    log.info("Loading locations.csv …")
    with open(LOCATIONS_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        loc_rows = list(reader)

    loc_inserted = 0
    for row in loc_rows:
        try:
            cur.execute("""
                INSERT INTO lfw_locations
                    (location_id, person_id, area_name, location_type,
                     latitude, longitude, city, state, country, recorded_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (location_id) DO NOTHING
            """, (
                int(row["location_id"]),
                int(row["person_id"]),
                row.get("area_name") or None,
                row.get("location_type") or None,
                float(row["latitude"]) if row.get("latitude") else None,
                float(row["longitude"]) if row.get("longitude") else None,
                row.get("city") or None,
                row.get("state") or None,
                row.get("country") or None,
                row.get("recorded_at") or None,
            ))
            loc_inserted += 1
        except Exception as e:
            log.debug(f"  Skip location {row.get('location_id')}: {e}")

    conn.commit()
    log.info(f"  Locations: {loc_inserted} inserted")

    # ── Load scars_marks.csv ──
    if SCARS_CSV.exists():
        log.info("Loading scars_marks.csv …")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS lfw_scars_marks (
                mark_id         INTEGER PRIMARY KEY,
                person_id       INTEGER REFERENCES lfw_persons(csv_person_id),
                mark_type       TEXT,
                body_location   TEXT,
                description     TEXT
            );
        """)
        conn.commit()
        with open(SCARS_CSV, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            scar_rows = list(reader)
        scar_inserted = 0
        for row in scar_rows:
            try:
                cur.execute("""
                    INSERT INTO lfw_scars_marks
                        (mark_id, person_id, mark_type, body_location, description)
                    VALUES (%s,%s,%s,%s,%s)
                    ON CONFLICT (mark_id) DO NOTHING
                """, (
                    int(row.get("mark_id") or 0) or None,
                    int(row["person_id"]) if row.get("person_id") else None,
                    row.get("mark_type") or None,
                    row.get("body_location") or None,
                    row.get("description") or None,
                ))
                scar_inserted += 1
            except Exception as e:
                log.debug(f"  Skip scar {row.get('mark_id')}: {e}")
        conn.commit()
        log.info(f"  Scars/marks: {scar_inserted} inserted")

    cur.close()
    conn.close()
    log.info("✅ PostgreSQL load complete")

    # Return person_id → full_name map for ChromaDB metadata
    person_map = {int(r["person_id"]): r.get("full_name", "") for r in rows}
    return person_map


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 3 & 4 — Generate embeddings + insert into ChromaDB
# ═══════════════════════════════════════════════════════════════════════════════

def ingest_chroma(person_map: dict, limit: int | None = None):
    """
    For each image in images.csv:
      1. Resolve local path
      2. Generate ArcFace embedding via DeepFace
      3. Upsert into ChromaDB with metadata
    """
    try:
        import chromadb
        from chromadb.config import Settings
    except ImportError:
        log.error("chromadb not installed. Run: pip install chromadb")
        sys.exit(1)

    try:
        from deepface import DeepFace
    except ImportError:
        log.error("deepface not installed. Run: pip install deepface tf-keras")
        sys.exit(1)

    # ── Setup ChromaDB ──
    CHROMA_PATH.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH),
        settings=Settings(anonymized_telemetry=False),
    )
    collection = client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        embedding_function=None,      # we supply our own
        metadata={"hnsw:space": "cosine"},
    )
    log.info(f"ChromaDB collection '{CHROMA_COLLECTION}' ready "
             f"(existing vectors: {collection.count()})")

    # ── Read images.csv ──
    with open(IMAGES_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        image_rows = list(reader)

    if limit:
        image_rows = image_rows[:limit]
        log.info(f"Processing first {limit} images (--limit flag)")
    else:
        log.info(f"Processing all {len(image_rows):,} images")

    # Track stats
    success = 0
    failed  = 0
    skipped = 0
    match_pairs: list[dict] = []

    # ── Batch buffer for ChromaDB ──
    BATCH_SIZE = 50
    batch_ids, batch_embs, batch_metas = [], [], []

    def flush_batch():
        nonlocal success
        if not batch_ids:
            return
        try:
            collection.upsert(
                ids=batch_ids,
                embeddings=batch_embs,
                metadatas=batch_metas,
            )
            success += len(batch_ids)
        except Exception as e:
            log.error(f"ChromaDB batch upsert failed: {e}")
        batch_ids.clear()
        batch_embs.clear()
        batch_metas.clear()

    start_time = time.time()

    for idx, row in enumerate(image_rows):
        image_id  = row.get("image_id", str(idx + 1))
        person_id = int(row["person_id"])
        kaggle_path = row["image_path"]

        # ── Resolve local file ──
        local_path = resolve_image_path(kaggle_path)
        if not local_path.exists():
            log.debug(f"  [SKIP] Image not found: {local_path}")
            skipped += 1
            continue

        # ── Generate embedding ──
        try:
            result = DeepFace.represent(
                img_path=str(local_path),
                model_name="ArcFace",
                enforce_detection=False,
                detector_backend="skip",   # faster; image already face-cropped in LFW
            )
            embedding = result[0]["embedding"]   # 512-dim vector
        except Exception as e:
            log.debug(f"  [FAIL] {local_path.name}: {e}")
            failed += 1
            continue

        # ── Build metadata ──
        full_name = person_map.get(person_id, f"person_{person_id}")
        meta = {
            "image_id":   str(image_id),
            "person_id":  str(person_id),
            "full_name":  full_name,
            "image_path": str(local_path.relative_to(ROOT)),
            "is_primary": str(row.get("is_primary", "False")).lower() == "true",
            "source":     row.get("source", "LFW"),
        }

        doc_id = f"img_{image_id}"
        batch_ids.append(doc_id)
        batch_embs.append(embedding)
        batch_metas.append(meta)

        if len(batch_ids) >= BATCH_SIZE:
            flush_batch()

        # Progress log every 100
        if (idx + 1) % 100 == 0:
            elapsed = time.time() - start_time
            rate = (idx + 1) / elapsed
            eta  = (len(image_rows) - idx - 1) / rate if rate > 0 else 0
            log.info(
                f"  [{idx+1:,}/{len(image_rows):,}] "
                f"✓{success} ✗{failed} skip{skipped} | "
                f"{rate:.1f} img/s | ETA {eta/60:.1f}m"
            )

    # Flush remaining
    flush_batch()

    elapsed = time.time() - start_time
    log.info(
        f"\n✅ ChromaDB ingestion done in {elapsed/60:.1f}m\n"
        f"   Inserted : {success:,}\n"
        f"   Failed   : {failed:,}\n"
        f"   Skipped  : {skipped:,}\n"
        f"   Total DB : {collection.count():,} vectors"
    )


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 5 — Generate match_results.csv (demo cross-search)
# ═══════════════════════════════════════════════════════════════════════════════

def generate_match_results():
    """
    Query ChromaDB: for each primary image, find nearest 5 neighbours
    from DIFFERENT persons and write to match_results.csv.
    """
    try:
        import chromadb
        from chromadb.config import Settings
    except ImportError:
        return

    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH),
        settings=Settings(anonymized_telemetry=False),
    )
    try:
        collection = client.get_collection(CHROMA_COLLECTION)
    except Exception:
        log.warning("ChromaDB collection not found — skipping match_results.csv")
        return

    count = collection.count()
    if count < 2:
        log.warning("Too few vectors for match generation")
        return

    log.info(f"Generating match_results.csv from {count:,} vectors …")

    # Fetch all primary image vectors
    results = collection.get(
        where={"is_primary": True},
        include=["embeddings", "metadatas"],
        limit=500,   # cap for demo
    )

    match_rows = []
    ids       = results["ids"]
    embeddings = results["embeddings"]
    metadatas  = results["metadatas"]

    for i, (doc_id, emb, meta) in enumerate(zip(ids, embeddings, metadatas)):
        query_person = meta["person_id"]

        try:
            qr = collection.query(
                query_embeddings=[emb],
                n_results=min(10, count),
                include=["metadatas", "distances"],
            )
        except Exception:
            continue

        for res_id, res_meta, dist in zip(
            qr["ids"][0], qr["metadatas"][0], qr["distances"][0]
        ):
            if res_id == doc_id:
                continue
            if res_meta["person_id"] == query_person:
                continue   # same person — not a match result

            similarity = round(1.0 - dist, 4)
            match_rows.append({
                "query_image_id":  meta["image_id"],
                "query_person_id": query_person,
                "query_name":      meta.get("full_name", ""),
                "match_image_id":  res_meta["image_id"],
                "match_person_id": res_meta["person_id"],
                "match_name":      res_meta.get("full_name", ""),
                "similarity_score": similarity,
                "match_status":    "pending",
            })

        if (i + 1) % 50 == 0:
            log.info(f"  Processed {i+1}/{len(ids)} queries …")

    # Write CSV
    if match_rows:
        with open(MATCH_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(match_rows[0].keys()))
            writer.writeheader()
            writer.writerows(match_rows)
        log.info(f"✅ match_results.csv → {len(match_rows):,} candidate pairs")
    else:
        log.warning("No match pairs generated")


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="LFW Dataset Ingestion Pipeline")
    parser.add_argument("--limit",        type=int,  default=None,
                        help="Max images to embed (default=all)")
    parser.add_argument("--skip-extract", action="store_true",
                        help="Skip tar extraction (if already done)")
    parser.add_argument("--skip-db",      action="store_true",
                        help="Skip PostgreSQL CSV loading")
    parser.add_argument("--skip-chroma",  action="store_true",
                        help="Skip ChromaDB embedding ingestion")
    args = parser.parse_args()

    log.info("=" * 60)
    log.info("  LFW Missing-Person Dataset Ingestion Pipeline")
    log.info("=" * 60)

    # Step 1 — Extract
    if not args.skip_extract:
        if LFW_EXTRACT.exists() and any(LFW_EXTRACT.iterdir()):
            log.info(f"LFW already extracted at {LFW_EXTRACT} — skipping extraction")
            log.info("  (use --skip-extract to suppress this check)")
        else:
            extract_lfw()
    else:
        log.info("Skipping extraction (--skip-extract)")

    # Step 2 — PostgreSQL
    person_map = {}
    if not args.skip_db:
        person_map = load_postgres()
    else:
        log.info("Skipping PostgreSQL load (--skip-db)")
        # Still build person_map from CSV for ChromaDB metadata
        if PERSONS_CSV.exists():
            with open(PERSONS_CSV, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    person_map[int(row["person_id"])] = row.get("full_name", "")

    # Step 3+4 — Embeddings + ChromaDB
    if not args.skip_chroma:
        ingest_chroma(person_map, limit=args.limit)
        generate_match_results()
    else:
        log.info("Skipping ChromaDB ingestion (--skip-chroma)")

    log.info("")
    log.info("🎉 Pipeline complete!")
    log.info(f"   LFW images   : {LFW_EXTRACT}")
    log.info(f"   ChromaDB     : {CHROMA_PATH}")
    log.info(f"   match_results: {MATCH_CSV}")
    log.info("")
    log.info("Next step: open http://localhost:8000/docs → POST /api/search/face")


if __name__ == "__main__":
    main()
