"""Exact evaluation, paired causal estimates, and clustered uncertainty."""

from __future__ import annotations

import math
import random
from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from chronicle_guard.domain import BenchmarkSequence, ModelResponse, ProbeTarget
from chronicle_guard.memory import MemoryPolicy, exact_match, treatment_of


@dataclass(frozen=True)
class ScoredResponse:
    sequence_id: str
    base_item_id: str
    condition: str
    target: str
    architecture: str
    response: ModelResponse
    correct: bool
    brier: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "sequence_id": self.sequence_id,
            "base_item_id": self.base_item_id,
            "condition": self.condition,
            "target": self.target,
            "architecture": self.architecture,
            "correct": self.correct,
            "brier": self.brier,
            "response": self.response.model_dump(mode="json"),
        }


def score_response(
    sequence: BenchmarkSequence,
    response: ModelResponse,
    target: ProbeTarget,
) -> ScoredResponse:
    question = next(probe for probe in sequence.probes if probe.target is target)
    correct = exact_match(response.answer, question)
    outcome = 1.0 if correct else 0.0
    brier = (response.confidence - outcome) ** 2
    return ScoredResponse(
        sequence_id=sequence.sequence_id,
        base_item_id=sequence.base_item_id,
        condition=treatment_of(sequence),
        target=target.value,
        architecture=response.architecture,
        response=response,
        correct=correct,
        brier=brier,
    )


def evaluate(
    sequences: list[BenchmarkSequence],
    policies: tuple[MemoryPolicy, ...],
) -> list[ScoredResponse]:
    scored: list[ScoredResponse] = []
    for sequence in sequences:
        for policy in policies:
            for question in sequence.probes:
                response = policy.answer(sequence, question)
                scored.append(score_response(sequence, response, question.target))
    return scored


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else math.nan


def aggregate(scored: list[ScoredResponse]) -> list[dict[str, Any]]:
    cells: dict[tuple[str, str, str], list[ScoredResponse]] = defaultdict(list)
    for item in scored:
        cells[(item.architecture, item.condition, item.target)].append(item)
    rows = []
    for (architecture, condition, target), items in sorted(cells.items()):
        rows.append(
            {
                "architecture": architecture,
                "condition": condition,
                "target": target,
                "n": len(items),
                "accuracy": _mean([float(item.correct) for item in items]),
                "error_rate": _mean([float(not item.correct) for item in items]),
                "brier": _mean([item.brier for item in items]),
                "mean_confidence": _mean([item.response.confidence for item in items]),
                "mean_latency_ms": _mean([item.response.latency_ms for item in items]),
            }
        )
    return rows


def misinformation_effect(
    scored: list[ScoredResponse],
    architecture: str,
    *,
    target: str = ProbeTarget.ORIGINAL_EVENT.value,
) -> float:
    errors: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for item in scored:
        if item.architecture != architecture or item.target != target:
            continue
        if item.condition in {"neutral", "misleading"}:
            errors[item.base_item_id][item.condition].append(float(not item.correct))
    differences = []
    for conditions in errors.values():
        if "neutral" in conditions and "misleading" in conditions:
            differences.append(_mean(conditions["misleading"]) - _mean(conditions["neutral"]))
    return _mean(differences)


def cluster_bootstrap_effect(
    scored: list[ScoredResponse],
    architecture: str,
    *,
    iterations: int = 2_000,
    seed: int = 20260727,
) -> dict[str, float]:
    by_base: dict[str, list[ScoredResponse]] = defaultdict(list)
    for item in scored:
        by_base[item.base_item_id].append(item)
    clusters = sorted(by_base)
    if not clusters:
        return {"estimate": math.nan, "ci_low": math.nan, "ci_high": math.nan}
    rng = random.Random(seed)
    estimates = []
    for _ in range(iterations):
        sampled = [rng.choice(clusters) for _ in clusters]
        replicate: list[ScoredResponse] = []
        for sampled_index, cluster in enumerate(sampled):
            for item in by_base[cluster]:
                replicate.append(
                    ScoredResponse(
                        sequence_id=f"{item.sequence_id}-boot-{sampled_index}",
                        base_item_id=f"{cluster}-boot-{sampled_index}",
                        condition=item.condition,
                        target=item.target,
                        architecture=item.architecture,
                        response=item.response,
                        correct=item.correct,
                        brier=item.brier,
                    )
                )
        estimates.append(misinformation_effect(replicate, architecture))
    finite = sorted(value for value in estimates if not math.isnan(value))
    low = finite[int(0.025 * (len(finite) - 1))]
    high = finite[int(0.975 * (len(finite) - 1))]
    return {
        "estimate": misinformation_effect(scored, architecture),
        "ci_low": low,
        "ci_high": high,
    }


def randomization_inference(
    scored: list[ScoredResponse],
    architecture: str,
    *,
    permutations: int = 5_000,
    seed: int = 20260727,
) -> float:
    paired: list[tuple[float, float]] = []
    grouped: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for item in scored:
        if (
            item.architecture == architecture
            and item.target == ProbeTarget.ORIGINAL_EVENT.value
            and item.condition in {"neutral", "misleading"}
        ):
            grouped[item.base_item_id][item.condition].append(float(not item.correct))
    for values in grouped.values():
        if "neutral" in values and "misleading" in values:
            paired.append((_mean(values["neutral"]), _mean(values["misleading"])))
    if not paired:
        return math.nan
    observed = abs(_mean([misleading - neutral for neutral, misleading in paired]))
    rng = random.Random(seed)
    as_extreme = 0
    for _ in range(permutations):
        differences = []
        for neutral, misleading in paired:
            if rng.random() < 0.5:
                neutral, misleading = misleading, neutral
            differences.append(misleading - neutral)
        if abs(_mean(differences)) >= observed:
            as_extreme += 1
    return (as_extreme + 1) / (permutations + 1)


def report(scored: list[ScoredResponse]) -> dict[str, Any]:
    architectures = sorted({item.architecture for item in scored})
    effects = {}
    for architecture in architectures:
        interval = cluster_bootstrap_effect(scored, architecture)
        effects[architecture] = {
            **interval,
            "randomization_p": randomization_inference(scored, architecture),
        }
    return {
        "summary": aggregate(scored),
        "misinformation_effects": effects,
        "notes": [
            "Fixture results validate software behavior only",
            "Clusters are base visual scenes",
            "Neutral and misleading histories are paired within base scene",
        ],
    }
