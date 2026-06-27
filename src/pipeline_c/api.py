from __future__ import annotations

import logging
from typing import Any

from flask import Flask, jsonify, request

from src.pipeline_c.case_service import CaseMatchRecord, CaseMatchService
from src.pipeline_c.decision_engine import NO_MATCH, POSSIBLE_MATCH, STRONG_MATCH, classify_score
from src.pipeline_c.scoring import score_candidate

logger = logging.getLogger(__name__)


def create_pipeline_c_app() -> Flask:
    """Create a Flask app that exposes Pipeline C processing endpoint."""

    app = Flask(__name__)

    @app.post("/process")
    def process_pipeline_c() -> Any:
        """POST /api/pipeline-c/process

        Input JSON:
        {
          "sighting_id": "S-123",                # required for persistence
          "candidates": [ ... ],
          "input_metadata": { ... }
        }

        Output JSON:
        {
          "top_matches": [ {person_id, score, label, status}, ... ],
          "summary": {"strong": int, "possible": int, "rejected": int}
        }
        """

        payload = request.get_json(silent=True) or {}

        sighting_id = payload.get("sighting_id")
        if not sighting_id or not isinstance(sighting_id, str):
            return (
                jsonify(
                    {
                        "error": {
                            "code": "MISSING_SIGHTING_ID",
                            "message": "sighting_id is required for case linking",
                        }
                    }
                ),
                400,
            )

        candidates = payload.get("candidates")
        if candidates is None:
            candidates = []
        if not isinstance(candidates, list):
            return (
                jsonify(
                    {
                        "error": {
                            "code": "INVALID_CANDIDATES",
                            "message": "candidates must be a list",
                        }
                    }
                ),
                400,
            )

        input_metadata = payload.get("input_metadata")
        if input_metadata is None:
            input_metadata = {}
        if not isinstance(input_metadata, dict):
            return (
                jsonify(
                    {
                        "error": {
                            "code": "INVALID_INPUT_METADATA",
                            "message": "input_metadata must be an object",
                        }
                    }
                ),
                400,
            )

        # ------------------------------------------------------------------
        # 1) Composite scoring + 2) Identity resolution (keep best per person)
        # ------------------------------------------------------------------
        best_by_person: dict[str, dict[str, Any]] = {}

        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue

            person_id = candidate.get("person_id")
            if not person_id:
                continue

            breakdown = score_candidate(candidate, input_metadata)
            decision = classify_score(breakdown.final_score)

            record = {
                "person_id": str(person_id),
                "score": breakdown.final_score,
                "label": decision.label,
                "status": decision.status,
            }

            existing = best_by_person.get(str(person_id))
            if existing is None or float(record["score"]) > float(existing["score"]):
                best_by_person[str(person_id)] = record

        resolved = list(best_by_person.values())
        resolved.sort(key=lambda x: float(x["score"]), reverse=True)

        # ------------------------------------------------------------------
        # 3) Decision summary
        # ------------------------------------------------------------------
        summary = {"strong": 0, "possible": 0, "rejected": 0}
        for item in resolved:
            label = item.get("label")
            if label == STRONG_MATCH:
                summary["strong"] += 1
            elif label == POSSIBLE_MATCH:
                summary["possible"] += 1
            else:
                summary["rejected"] += 1

        # ------------------------------------------------------------------
        # 4) Case linking persistence
        # ------------------------------------------------------------------
        to_store: list[CaseMatchRecord] = []
        for item in resolved:
            if item["label"] == STRONG_MATCH:
                to_store.append(
                    CaseMatchRecord(
                        person_id=item["person_id"],
                        sighting_id=sighting_id,
                        score=float(item["score"]),
                        status="confirmed",
                    )
                )
            elif item["label"] == POSSIBLE_MATCH:
                to_store.append(
                    CaseMatchRecord(
                        person_id=item["person_id"],
                        sighting_id=sighting_id,
                        score=float(item["score"]),
                        status="pending",
                    )
                )

        if to_store:
            # If DB persistence fails, we error out (don’t silently drop case links).
            service = CaseMatchService()
            service.create_case_matches(to_store)

        # ------------------------------------------------------------------
        # 5) Alerts (simulated)
        # ------------------------------------------------------------------
        for item in resolved:
            if item["label"] == STRONG_MATCH:
                logger.warning(f"🚨 ALERT: Strong match found for person_id={item['person_id']}")
            elif item["label"] == POSSIBLE_MATCH:
                logger.info(f"⚠️ Review required for person_id={item['person_id']}")
            else:
                logger.debug(f"No match for person_id={item['person_id']}")

        # ------------------------------------------------------------------
        # 6) Final output (top 3, excluding NO_MATCH)
        # ------------------------------------------------------------------
        top_matches = [
            {
                "person_id": item["person_id"],
                "score": float(item["score"]),
                "label": item["label"],
                "status": item["status"],
            }
            for item in resolved
            if item["label"] != NO_MATCH
        ][:3]

        return jsonify({"top_matches": top_matches, "summary": summary})

    return app
