from __future__ import annotations

from dataclasses import dataclass


STRONG_MATCH = "STRONG_MATCH"
POSSIBLE_MATCH = "POSSIBLE_MATCH"
NO_MATCH = "NO_MATCH"


@dataclass(frozen=True, slots=True)
class Decision:
    """Decision output from Pipeline C."""

    label: str
    # Case-match status for persistence and review workflow.
    status: str | None


def classify_score(score: float) -> Decision:
    """Classify a final score into a match label and persistence status."""

    if score >= 0.85:
        return Decision(label=STRONG_MATCH, status="confirmed")
    if score >= 0.65:
        return Decision(label=POSSIBLE_MATCH, status="pending")
    return Decision(label=NO_MATCH, status=None)
