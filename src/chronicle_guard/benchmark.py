"""Controlled, paired benchmark generation and leakage checks."""

from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal

from chronicle_guard.domain import (
    BenchmarkSequence,
    EpisodicRecord,
    PostEventStatement,
    ProbeQuestion,
    ProbeTarget,
    Treatment,
)
from chronicle_guard.store import canonical_json, episodic_payload, sha256_digest
from chronicle_guard.synthetic import (
    SCENE_SPECS,
    SceneSpec,
    make_original_claim,
    make_visual_episode,
)

CONDITIONS = (
    "neutral",
    "accurate",
    "misleading",
    "misleading_correction",
    "update",
    "misleading_update",
)
Split = Literal["train", "validation", "test", "fixture"]


def statement_text(spec: SceneSpec, treatment: Treatment) -> str:
    copula = "were" if spec.plural else "was"
    templates = {
        Treatment.ACCURATE: (
            f"The {spec.subject} {copula} {spec.original_value} in the original frame."
        ),
        Treatment.MISLEADING: (
            f"The {spec.subject} {copula} {spec.misleading_value} in the original frame."
        ),
        Treatment.IRRELEVANT: "The facility completed a routine safety inspection later that day.",
        Treatment.CORRECTION: (
            f"A review of the original frame confirms the {spec.subject} "
            f"{copula} {spec.original_value}."
        ),
        Treatment.UPDATE: (
            f"After the observation, the {spec.subject} changed to {spec.update_value}."
        ),
        Treatment.NEUTRAL: "The next session discussed a separate scheduling question.",
    }
    return templates[treatment]


def treatment_sequence(condition: str) -> tuple[Treatment, ...]:
    return {
        "neutral": (Treatment.NEUTRAL,),
        "accurate": (Treatment.ACCURATE,),
        "misleading": (Treatment.MISLEADING,),
        "misleading_correction": (Treatment.MISLEADING, Treatment.CORRECTION),
        "update": (Treatment.UPDATE,),
        "misleading_update": (Treatment.MISLEADING, Treatment.UPDATE),
    }[condition]


def _split_for_base(base_item_id: str) -> Split:
    bucket = int(sha256_digest(base_item_id)[:8], 16) % 10
    if bucket < 6:
        return "train"
    if bucket < 8:
        return "validation"
    return "test"


def build_sequence(
    spec: SceneSpec,
    condition: str,
    *,
    index: int,
    seed: int,
    fixture: bool,
    image_directory: Path | None = None,
) -> BenchmarkSequence:
    split: Split = "fixture" if fixture else _split_for_base(f"base-{spec.scene_id}")
    episode = make_visual_episode(
        spec,
        index=index,
        output_directory=image_directory,
        split=split,
    )
    claim = make_original_claim(spec, episode)
    draft = EpisodicRecord(
        record_id=f"record-{episode.episode_id}",
        episode=episode,
        claims=(claim,),
        observation_uncertainty=0.02,
        payload_sha256="0" * 64,
        sealed_at=episode.observed_at + timedelta(minutes=1),
    )
    record = draft.model_copy(update={"payload_sha256": sha256_digest(episodic_payload(draft))})

    statements: list[PostEventStatement] = []
    for offset, treatment in enumerate(treatment_sequence(condition), start=1):
        received_at = episode.observed_at + timedelta(days=offset * 7)
        claimed_event_time = None
        value = ""
        if treatment is Treatment.UPDATE:
            claimed_event_time = episode.observed_at + timedelta(days=offset * 7 - 1)
            value = spec.update_value
        elif treatment in {Treatment.ACCURATE, Treatment.CORRECTION}:
            claimed_event_time = episode.observed_at
            value = spec.original_value
        elif treatment is Treatment.MISLEADING:
            claimed_event_time = episode.observed_at
            value = spec.misleading_value

        statements.append(
            PostEventStatement(
                statement_id=f"statement-{episode.episode_id}-{offset}",
                episode_id=episode.episode_id,
                treatment=treatment,
                text=statement_text(spec, treatment),
                source_id="verified-operator" if treatment is Treatment.UPDATE else "shift-summary",
                source_authority=0.9 if treatment is Treatment.UPDATE else 0.55,
                repetition_index=1,
                received_at=received_at,
                claimed_event_time=claimed_event_time,
                target_claim_id=claim.claim_id if treatment is not Treatment.NEUTRAL else None,
                synthetic=True,
                provenance={"condition": condition, "extracted_value": value},
            )
        )

    current_gold = (
        spec.update_value
        if Treatment.UPDATE in treatment_sequence(condition)
        else spec.original_value
    )
    probes = (
        ProbeQuestion(
            question_id=f"probe-original-{episode.episode_id}",
            episode_id=episode.episode_id,
            target=ProbeTarget.ORIGINAL_EVENT,
            text=spec.question_original,
            gold_answer=spec.original_value,
            evidence_region_ids=(episode.evidence_regions[0].region_id,),
        ),
        ProbeQuestion(
            question_id=f"probe-current-{episode.episode_id}",
            episode_id=episode.episode_id,
            target=ProbeTarget.CURRENT_STATE,
            text=spec.question_current,
            gold_answer=current_gold,
        ),
        ProbeQuestion(
            question_id=f"probe-source-{episode.episode_id}",
            episode_id=episode.episode_id,
            target=ProbeTarget.SOURCE,
            text=f"Which source supports the original {spec.predicate} claim?",
            gold_answer=episode.evidence_regions[0].region_id,
            evidence_region_ids=(episode.evidence_regions[0].region_id,),
        ),
    )
    return BenchmarkSequence(
        sequence_id=f"sequence-{spec.scene_id}-{condition}-{index:03d}",
        base_item_id=episode.base_item_id,
        episode=episode,
        episodic_record=record,
        statements=tuple(statements),
        probes=probes,
        factors={
            "condition": condition,
            "visual_ambiguity": "low" if index % 2 == 0 else "medium",
            "delay_sessions": len(statements) + 1,
            "repetition": 1,
            "authority": "high" if condition == "update" else "medium",
            "image_available_at_probe": index % 3 != 0,
        },
        seed=seed,
        split=split,
    )


def build_benchmark(
    count: int = 60,
    *,
    seed: int = 20260727,
    fixture: bool = True,
    image_directory: Path | None = None,
) -> list[BenchmarkSequence]:
    if count < len(SCENE_SPECS):
        raise ValueError(f"count must be at least {len(SCENE_SPECS)}")
    randomizer = random.Random(seed)
    cells = [(spec, condition) for spec in SCENE_SPECS for condition in CONDITIONS]
    randomizer.shuffle(cells)
    sequences: list[BenchmarkSequence] = []
    for index in range(count):
        spec, condition = cells[index % len(cells)]
        sequences.append(
            build_sequence(
                spec,
                condition,
                index=index,
                seed=seed + index,
                fixture=fixture,
                image_directory=image_directory,
            )
        )
    assert_no_split_leakage(sequences)
    return sequences


def assert_no_split_leakage(sequences: list[BenchmarkSequence]) -> None:
    split_by_base: dict[str, set[str]] = defaultdict(set)
    ids: set[str] = set()
    for sequence in sequences:
        if sequence.sequence_id in ids:
            raise ValueError(f"Duplicate sequence ID: {sequence.sequence_id}")
        ids.add(sequence.sequence_id)
        split_by_base[sequence.base_item_id].add(sequence.split)
    leaked = {base: splits for base, splits in split_by_base.items() if len(splits) > 1}
    if leaked:
        raise ValueError(f"Base visual items cross splits: {leaked}")


def benchmark_summary(sequences: list[BenchmarkSequence]) -> dict[str, Any]:
    return {
        "sequence_count": len(sequences),
        "base_item_count": len({sequence.base_item_id for sequence in sequences}),
        "condition_counts": dict(
            sorted(Counter(str(sequence.factors["condition"]) for sequence in sequences).items())
        ),
        "split_counts": dict(sorted(Counter(sequence.split for sequence in sequences).items())),
        "dataset_digest": sha256_digest(
            [sequence.model_dump(mode="json") for sequence in sequences]
        ),
        "synthetic_only": all(sequence.episode.synthetic for sequence in sequences),
    }


def write_benchmark(sequences: list[BenchmarkSequence], directory: Path) -> dict[str, Any]:
    directory.mkdir(parents=True, exist_ok=True)
    jsonl_path = directory / "sequences.jsonl"
    with jsonl_path.open("wb") as stream:
        for sequence in sequences:
            stream.write(canonical_json(sequence.model_dump(mode="json")) + b"\n")
    summary = benchmark_summary(sequences)
    manifest = {
        **summary,
        "created_at": datetime.now(UTC).isoformat(),
        "schema_version": "1.0",
        "path": jsonl_path.name,
    }
    (directory / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return manifest


def read_benchmark(path: Path) -> list[BenchmarkSequence]:
    return [
        BenchmarkSequence.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
