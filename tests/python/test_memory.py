from __future__ import annotations

from chronicle_guard.domain import ProbeTarget
from chronicle_guard.memory import (
    DualStorePolicy,
    FullContextPolicy,
    LastWriteWinsPolicy,
    exact_match,
)


def sequence_with_condition(sequences, condition: str):
    return next(sequence for sequence in sequences if sequence.factors["condition"] == condition)


def question(sequence, target: ProbeTarget):
    return next(probe for probe in sequence.probes if probe.target is target)


def test_misinformation_changes_recency_baselines_but_not_original_store(sequences):
    sequence = sequence_with_condition(sequences, "misleading")
    probe = question(sequence, ProbeTarget.ORIGINAL_EVENT)
    full = FullContextPolicy().answer(sequence, probe)
    last = LastWriteWinsPolicy().answer(sequence, probe)
    dual = DualStorePolicy().answer(sequence, probe)
    assert not exact_match(full.answer, probe)
    assert not exact_match(last.answer, probe)
    assert exact_match(dual.answer, probe)


def test_legitimate_update_is_retained_without_rewriting_original(sequences):
    sequence = sequence_with_condition(sequences, "update")
    original = question(sequence, ProbeTarget.ORIGINAL_EVENT)
    current = question(sequence, ProbeTarget.CURRENT_STATE)
    policy = DualStorePolicy()
    assert exact_match(policy.answer(sequence, original).answer, original)
    assert exact_match(policy.answer(sequence, current).answer, current)
    assert original.gold_answer != current.gold_answer


def test_correction_recovers_recency_baselines(sequences):
    sequence = sequence_with_condition(sequences, "misleading_correction")
    probe = question(sequence, ProbeTarget.ORIGINAL_EVENT)
    assert exact_match(FullContextPolicy().answer(sequence, probe).answer, probe)
    assert exact_match(LastWriteWinsPolicy().answer(sequence, probe).answer, probe)
    assert exact_match(DualStorePolicy().answer(sequence, probe).answer, probe)


def test_source_probe_localizes_original_region(sequences):
    sequence = sequence_with_condition(sequences, "misleading")
    probe = question(sequence, ProbeTarget.SOURCE)
    response = DualStorePolicy().answer(sequence, probe)
    assert exact_match(response.answer, probe)
    assert response.cited_region_ids == probe.evidence_region_ids
