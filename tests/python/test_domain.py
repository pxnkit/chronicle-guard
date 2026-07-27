from __future__ import annotations

import pytest
from pydantic import ValidationError

from chronicle_guard.benchmark import build_benchmark
from chronicle_guard.domain import (
    EvidenceRegion,
    ReconsolidationDecision,
    StatementKind,
    StoreRoute,
)


def test_episode_and_record_are_immutable():
    sequence = build_benchmark(60)[0]
    with pytest.raises(ValidationError):
        sequence.episode.episode_id = "mutated"


def test_evidence_region_must_fit_inside_frame():
    with pytest.raises(ValidationError, match="inside the image frame"):
        EvidenceRegion(
            region_id="outside",
            x=0.8,
            y=0.2,
            width=0.3,
            height=0.2,
            description="invalid region",
        )


def test_decision_can_never_authorize_destructive_change():
    with pytest.raises(ValidationError, match="never permits destructive episodic changes"):
        ReconsolidationDecision(
            decision_id="decision-1",
            statement_id="statement-1",
            kind=StatementKind.CORRECTION,
            route=StoreRoute.REPORT_LEDGER,
            confidence=0.9,
            reasons=("test",),
            destructive_change_allowed=True,
        )


def test_scene_specs_are_frozen():
    sequence = build_benchmark(60)[0]
    with pytest.raises(ValidationError):
        sequence.seed = 12
