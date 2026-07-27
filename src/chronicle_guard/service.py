"""Application service coordinating gates, stores, policies, and exports."""

from __future__ import annotations

from datetime import UTC, datetime
from threading import RLock
from typing import Any

from chronicle_guard.benchmark import build_benchmark
from chronicle_guard.domain import (
    BeliefVersion,
    BenchmarkSequence,
    PostEventStatement,
    ProbeTarget,
    ReconsolidationDecision,
)
from chronicle_guard.gate import ReconsolidationGate
from chronicle_guard.memory import default_policies
from chronicle_guard.store import MemoryLedger


class ExperimentService:
    """Stateful service used by FastAPI and integration tests."""

    def __init__(self, *, fixture_count: int = 60, seed: int = 20260727) -> None:
        self._lock = RLock()
        self.ledger = MemoryLedger()
        self.gate = ReconsolidationGate()
        self.sequences = {
            sequence.sequence_id: sequence
            for sequence in build_benchmark(fixture_count, seed=seed, fixture=True)
        }
        self._active_statements: dict[str, list[PostEventStatement]] = {}
        for sequence in self.sequences.values():
            self.ledger.seal_episode(sequence.episodic_record)
            self._active_statements[sequence.episode.episode_id] = []

    def catalog(self) -> list[dict[str, Any]]:
        return [
            {
                "sequence_id": sequence.sequence_id,
                "base_item_id": sequence.base_item_id,
                "episode_id": sequence.episode.episode_id,
                "condition": sequence.factors["condition"],
                "split": sequence.split,
                "synthetic": sequence.episode.synthetic,
                "probes": [
                    {"target": probe.target.value, "text": probe.text} for probe in sequence.probes
                ],
            }
            for sequence in self.sequences.values()
        ]

    def sequence(self, sequence_id: str) -> BenchmarkSequence:
        try:
            return self.sequences[sequence_id]
        except KeyError as error:
            raise KeyError(f"Unknown sequence {sequence_id}") from error

    def ingest(
        self,
        sequence_id: str,
        statement: PostEventStatement,
    ) -> tuple[ReconsolidationDecision, BeliefVersion | None]:
        sequence = self.sequence(sequence_id)
        if statement.episode_id != sequence.episode.episode_id:
            raise ValueError("Statement episode does not match sequence episode")
        original_claim = sequence.episodic_record.claims[0]
        value = statement.provenance.get("extracted_value") or None
        decision = self.gate.decide(statement, original_claim, value)
        belief = None
        with self._lock:
            self.ledger.append_statement(statement, decision)
            self._active_statements[statement.episode_id].append(statement)
            if decision.route.value == "belief_timeline" and value:
                prior = self.ledger.current_belief(
                    statement.episode_id,
                    original_claim.subject,
                    original_claim.predicate,
                    at=statement.claimed_event_time or statement.received_at,
                )
                belief = self.gate.belief_from_update(
                    statement,
                    original_claim,
                    value,
                    recorded_at=datetime.now(UTC),
                    supersedes=prior,
                )
                self.ledger.append_belief(belief)
        return decision, belief

    def probe(
        self,
        sequence_id: str,
        target: ProbeTarget,
    ) -> list[dict[str, Any]]:
        base = self.sequence(sequence_id)
        episode_id = base.episode.episode_id
        sequence = base.model_copy(
            update={"statements": tuple(self._active_statements[episode_id]) or base.statements}
        )
        question = next(probe for probe in sequence.probes if probe.target is target)
        results = []
        for policy in default_policies():
            response = policy.answer(sequence, question)
            results.append(
                {
                    "architecture": response.architecture,
                    "answer": response.answer,
                    "confidence": response.confidence,
                    "cited_memory_ids": response.cited_memory_ids,
                    "cited_region_ids": response.cited_region_ids,
                    "correct": response.answer.casefold() == question.gold_answer.casefold(),
                }
            )
        return results

    def episode_snapshot(self, sequence_id: str) -> dict[str, Any]:
        sequence = self.sequence(sequence_id)
        return self.ledger.snapshot(sequence.episode.episode_id)
