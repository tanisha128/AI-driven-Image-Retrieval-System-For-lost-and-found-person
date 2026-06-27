"""
Fix image paths in dataset/images.csv:
  /kaggle/working/lfw/lfw/<Name>/<img>.jpg
  →  dataset/lfw/<Name>/<img>.jpg

Run AFTER extract_lfw step (so we can verify file existence).
"""
from __future__ import annotations
import csv
import sys
from pathlib import Path

ROOT     = Path(__file__).resolve().parent.parent
IMG_CSV  = ROOT / "dataset" / "images.csv"
LFW_DIR  = ROOT / "dataset" / "lfw"

def fix():
    with open(IMG_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows   = list(reader)
        fields = reader.fieldnames

    found = 0
    missing = 0
    for row in rows:
        kaggle = row["image_path"]
        parts  = Path(kaggle).parts
        # strip everything up-to and including the last 'lfw' segment
        try:
            lfw_idx = len(parts) - 1 - parts[::-1].index("lfw")
            rel = Path(*parts[lfw_idx + 1:])
        except ValueError:
            rel = Path(*parts[-2:])

        local = LFW_DIR / rel
        # store relative-to-root path (portable)
        new_path = f"dataset/lfw/{rel}"
        row["image_path"] = new_path

        if local.exists():
            found += 1
        else:
            missing += 1

    # Add 'embedding_id' column if not present
    if "embedding_id" not in fields:
        fields = list(fields) + ["embedding_id"]
        for row in rows:
            row.setdefault("embedding_id", "")

    with open(IMG_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    print(f"✅ images.csv updated: {found} paths verified, {missing} not-found yet")
    if missing > 0:
        print("   Run the extraction step first: python scripts/ingest_lfw_dataset.py --skip-db --skip-chroma")

if __name__ == "__main__":
    fix()
