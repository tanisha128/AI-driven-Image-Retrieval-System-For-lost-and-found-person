"""
Migrate data from lfw_persons table to persons table
This allows the dashboard to display the LFW dataset as demo data.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

# Add project root to sys.path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("migrate_lfw")


def migrate_lfw_to_persons():
    """Copy data from lfw_persons, lfw_locations, lfw_scars_marks to persons tables."""
    try:
        import psycopg2
    except ImportError:
        log.error("psycopg2 not installed. Run: pip install psycopg2-binary")
        sys.exit(1)

    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")

    db_url = os.getenv("DATABASE_URL", "")
    conn_str = db_url.replace("postgresql+asyncpg://", "postgresql://")

    log.info(f"Connecting to PostgreSQL: {conn_str[:40]}…")
    try:
        conn = psycopg2.connect(conn_str)
    except Exception as e:
        log.error(f"Cannot connect to PostgreSQL: {e}")
        sys.exit(1)

    cur = conn.cursor()

    # ── Check if lfw_persons exists and has data ──
    try:
        cur.execute("SELECT COUNT(*) FROM lfw_persons")
        lfw_count = cur.fetchone()[0]
        log.info(f"Found {lfw_count} records in lfw_persons table")
        
        if lfw_count == 0:
            log.warning("lfw_persons table is empty. Run: python scripts/ingest_lfw_dataset.py first")
            return
    except Exception as e:
        log.error(f"lfw_persons table not found: {e}")
        log.warning("Run: python scripts/ingest_lfw_dataset.py first")
        return

    # ── Migrate persons ──
    log.info("Migrating lfw_persons → persons …")
    
    try:
        cur.execute("""
            INSERT INTO persons (
                person_id, full_name, gender, reported_age, predicted_age,
                age_confidence, record_type, status, skin_tone,
                height_cm, weight_kg, reporter_name,
                date_of_incident, date_of_upload, created_at, updated_at
            )
            SELECT 
                gen_random_uuid(),
                full_name,
                CASE 
                    WHEN LOWER(gender) = 'male' THEN 'male'::gender_enum
                    WHEN LOWER(gender) = 'female' THEN 'female'::gender_enum
                    ELSE 'unknown'::gender_enum
                END,
                reported_age,
                predicted_age,
                age_confidence,
                CASE 
                    WHEN LOWER(record_type) = 'missing' THEN 'missing'::record_type_enum
                    WHEN LOWER(record_type) = 'found' THEN 'found'::record_type_enum
                    ELSE 'missing'::record_type_enum
                END,
                CASE 
                    WHEN LOWER(status) = 'open' THEN 'open'::case_status_enum
                    WHEN LOWER(status) = 'closed' THEN 'closed'::case_status_enum
                    WHEN LOWER(status) = 'matched' THEN 'matched'::case_status_enum
                    ELSE 'open'::case_status_enum
                END,
                skin_tone,
                height_cm,
                weight_kg,
                reporter_name,
                date_of_incident,
                date_of_upload,
                COALESCE(created_at, CURRENT_TIMESTAMP),
                CURRENT_TIMESTAMP
            FROM lfw_persons
            ON CONFLICT DO NOTHING
        """)
        
        migrated = cur.rowcount
        conn.commit()
        log.info(f"✅ Migrated {migrated} persons")
        
    except Exception as e:
        log.error(f"Error migrating persons: {e}")
        conn.rollback()
        return

    # ── Migrate locations ──
    log.info("Migrating lfw_locations → locations …")
    
    try:
        cur.execute("""
            INSERT INTO locations (
                location_id, person_id, area_name, location_type,
                latitude, longitude, city, state, country, recorded_at
            )
            SELECT 
                gen_random_uuid(),
                p.person_id,
                l.area_name,
                CASE 
                    WHEN LOWER(l.location_type) = 'last_seen' THEN 'last_seen'::location_type_enum
                    WHEN LOWER(l.location_type) = 'found' THEN 'found'::location_type_enum
                    WHEN LOWER(l.location_type) = 'sighting' THEN 'sighting'::location_type_enum
                    ELSE 'last_seen'::location_type_enum
                END,
                l.latitude,
                l.longitude,
                l.city,
                l.state,
                l.country,
                l.recorded_at
            FROM lfw_locations l
            JOIN lfw_persons lfw ON lfw.csv_person_id = l.person_id
            JOIN persons p ON p.full_name = lfw.full_name
            ON CONFLICT DO NOTHING
        """)
        
        loc_migrated = cur.rowcount
        conn.commit()
        log.info(f"✅ Migrated {loc_migrated} locations")
        
    except Exception as e:
        log.warning(f"Error migrating locations (non-critical): {e}")
        conn.rollback()

    # ── Migrate scars/marks ──
    log.info("Migrating lfw_scars_marks → scars_marks …")
    
    try:
        cur.execute("""
            INSERT INTO scars_marks (
                mark_id, person_id, mark_type, body_location, description
            )
            SELECT 
                gen_random_uuid(),
                p.person_id,
                CASE 
                    WHEN LOWER(s.mark_type) IN ('scar', 'burn', 'tattoo', 'birthmark', 'mole', 'other') 
                    THEN s.mark_type::mark_type_enum
                    ELSE 'other'::mark_type_enum
                END,
                s.body_location,
                s.description
            FROM lfw_scars_marks s
            JOIN lfw_persons lfw ON lfw.csv_person_id = s.person_id
            JOIN persons p ON p.full_name = lfw.full_name
            ON CONFLICT DO NOTHING
        """)
        
        scar_migrated = cur.rowcount
        conn.commit()
        log.info(f"✅ Migrated {scar_migrated} scars/marks")
        
    except Exception as e:
        log.warning(f"Error migrating scars/marks (non-critical): {e}")
        conn.rollback()

    # ── Final statistics ──
    cur.execute("SELECT COUNT(*) FROM persons")
    total_persons = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM persons WHERE record_type = 'missing'")
    missing_count = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM persons WHERE record_type = 'found'")
    found_count = cur.fetchone()[0]
    
    log.info("")
    log.info("=" * 60)
    log.info(f"✅ Migration complete!")
    log.info(f"   Total persons: {total_persons}")
    log.info(f"   Missing: {missing_count}")
    log.info(f"   Found: {found_count}")
    log.info("=" * 60)
    log.info("")
    log.info("Dashboard should now display data at: http://localhost:5173/dashboard")
    
    conn.close()


if __name__ == "__main__":
    migrate_lfw_to_persons()
