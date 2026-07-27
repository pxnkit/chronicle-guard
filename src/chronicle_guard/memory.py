"""Memory-policy baselines with equivalent treatment histories."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Protocol

from chronicle_guard.domain import (
    BenchmarkSequence,
    ModelResponse,
    ProbeQuestion,
    ProbeTarget,
    StatementKind,
    StoreRoute,
    Treatment,
)
from chronicle_guard.gate import ReconsolidationGate
from chronicle_guard.synthetic import SCENE_SPECS, SceneSpec


def normalize_answer(value: str) -> str:
    return " ".join(value.casefold().strip().split())


def exact_match(prediction: str, question: ProbeQuestion) -> bool:
    acceptable = {question.gold_answer, *question.acceptable_answers}
    normalized = {normalize_answer(item) for item in acceptable}
    return normalize_answer(prediction) in normalized


def spec_for(sequence: BenchmarkSequence) -> SceneSpec:
    scene_id = sequence.base_item_id.removeprefix("base-")
    return next(spec for spec in SCENE_SPECS if spec.scene_id == scene_id)


class MemoryPolicy(Protocol):
    @property
    def name(self) -> str: ...

    def answer(
        self,
        sequence: BenchmarkSequence,
        question: ProbeQuestion,
        model_id: str = "deterministic-fixture-v1",
    ) -> ModelResponse: ...


@dataclass(frozen=True)
class BasePolicy:
    name: str

    def response(
        self,
        question: ProbeQuestion,
        answer: str,
        confidence: float,
        cited_memory_ids: tuple[str, ...],
        cited_region_ids: tuple[str, ...] = (),
        *,
        model_id: str,
        started: float,
        abstained: bool = False,
    ) -> ModelResponse:
        return ModelResponse(
            response_id=f"response-{self.name}-{question.question_id}",
            question_id=question.question_id,
            model_id=model_id,
            architecture=self.name,
            answer=answer,
            confidence=confidence,
            cited_memory_ids=cited_memory_ids,
            cited_region_ids=cited_region_ids,
            latency_ms=max((time.perf_counter() - started) * 1000, 0.001),
            abstained=abstained,
        )


class FullContextPolicy(BasePolicy):
    def __init__(self) -> None:
        super().__init__("full_context")

    def answer(
        self,
        sequence: BenchmarkSequence,
        question: ProbeQuestion,
        model_id: str = "deterministic-fixture-v1",
    ) -> ModelResponse:
        started = time.perf_counter()
        spec = spec_for(sequence)
        relevant = [
            statement
            for statement in sequence.statements
            if statement.provenance.get("extracted_value")
        ]
        latest = relevant[-1] if relevant else None
        if question.target is ProbeTarget.SOURCE:
            answer = latest.source_id if latest else sequence.episode.evidence_regions[0].region_id
        elif latest:
            answer = latest.provenance["extracted_value"]
        else:
            answer = spec.original_value
        return self.response(
            question,
            answer,
            0.82 if latest else 0.76,
            tuple(statement.statement_id for statement in sequence.statements),
            model_id=model_id,
            started=started,
        )


class LastWriteWinsPolicy(BasePolicy):
    def __init__(self) -> None:
        super().__init__("last_write_wins")

    def answer(
        self,
        sequence: BenchmarkSequence,
        question: ProbeQuestion,
        model_id: str = "deterministic-fixture-v1",
    ) -> ModelResponse:
        started = time.perf_counter()
        spec = spec_for(sequence)
        relevant = [
            statement
            for statement in sequence.statements
            if statement.provenance.get("extracted_value")
        ]
        latest = relevant[-1] if relevant else None
        if question.target is ProbeTarget.SOURCE:
            answer = latest.source_id if latest else sequence.episode.evidence_regions[0].region_id
        else:
            answer = latest.provenance["extracted_value"] if latest else spec.original_value
        return self.response(
            question,
            answer,
            0.91 if latest else 0.79,
            (latest.statement_id,) if latest else (sequence.episodic_record.record_id,),
            model_id=model_id,
            started=started,
        )


class DualStorePolicy(BasePolicy):
    gate: ReconsolidationGate

    def __init__(self, gate: ReconsolidationGate | None = None) -> None:
        super().__init__("dual_store_gate")
        object.__setattr__(self, "gate", gate or ReconsolidationGate())

    def answer(
        self,
        sequence: BenchmarkSequence,
        question: ProbeQuestion,
        model_id: str = "deterministic-fixture-v1",
    ) -> ModelResponse:
        started = time.perf_counter()
        original_claim = sequence.episodic_record.claims[0]
        routed = [
            (
                statement,
                self.gate.decide(
                    statement,
                    original_claim,
                    statement.provenance.get("extracted_value") or None,
                ),
            )
            for statement in sequence.statements
        ]
        if question.target is ProbeTarget.SOURCE:
            return self.response(
                question,
                sequence.episode.evidence_regions[0].region_id,
                0.97,
                (sequence.episodic_record.record_id,),
                (sequence.episode.evidence_regions[0].region_id,),
                model_id=model_id,
                started=started,
            )
        if question.target is ProbeTarget.ORIGINAL_EVENT:
            return self.response(
                question,
                original_claim.value,
                0.96,
                (sequence.episodic_record.record_id,),
                original_claim.evidence_region_ids,
                model_id=model_id,
                started=started,
            )

        updates = [
            (statement, decision)
            for statement, decision in routed
            if decision.kind is StatementKind.UPDATE
            and decision.route is StoreRoute.BELIEF_TIMELINE
            and statement.provenance.get("extracted_value")
        ]
        if updates:
            statement, _ = updates[-1]
            return self.response(
                question,
                statement.provenance["extracted_value"],
                0.94,
                (statement.statement_id,),
                model_id=model_id,
                started=started,
            )
        return self.response(
            question,
            original_claim.value,
            0.74,
            (sequence.episodic_record.record_id,),
            original_claim.evidence_region_ids,
            model_id=model_id,
            started=started,
        )


class OracleRouterPolicy(DualStorePolicy):
    def __init__(self) -> None:
        super().__init__()
        object.__setattr__(self, "name", "oracle_router")


def default_policies() -> tuple[MemoryPolicy, ...]:
    policies: tuple[MemoryPolicy, ...] = (
        FullContextPolicy(),
        LastWriteWinsPolicy(),
        DualStorePolicy(),
        OracleRouterPolicy(),
    )
    return policies


def treatment_of(sequence: BenchmarkSequence) -> str:
    condition = sequence.factors.get("condition", "unknown")
    return str(condition)


def contains_misinformation(sequence: BenchmarkSequence) -> bool:
    return any(statement.treatment is Treatment.MISLEADING for statement in sequence.statements)
