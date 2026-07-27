from __future__ import annotations

from chronicle_guard.evaluation import (
    aggregate,
    cluster_bootstrap_effect,
    evaluate,
    misinformation_effect,
    randomization_inference,
    report,
)
from chronicle_guard.memory import DualStorePolicy, FullContextPolicy, LastWriteWinsPolicy


def test_fixture_effects_are_computed_from_paired_items(sequences):
    scored = evaluate(
        sequences,
        (FullContextPolicy(), LastWriteWinsPolicy(), DualStorePolicy()),
    )
    assert misinformation_effect(scored, "full_context") == 1.0
    assert misinformation_effect(scored, "last_write_wins") == 1.0
    assert misinformation_effect(scored, "dual_store_gate") == 0.0


def test_cluster_bootstrap_and_randomization_are_reproducible(sequences):
    scored = evaluate(sequences, (FullContextPolicy(),))
    first = cluster_bootstrap_effect(scored, "full_context", iterations=100, seed=7)
    second = cluster_bootstrap_effect(scored, "full_context", iterations=100, seed=7)
    assert first == second
    assert first["estimate"] == 1.0
    assert (
        0.0
        <= randomization_inference(
            scored,
            "full_context",
            permutations=200,
            seed=7,
        )
        <= 1.0
    )


def test_report_keeps_model_specific_results(sequences):
    scored = evaluate(sequences, (FullContextPolicy(), DualStorePolicy()))
    analysis = report(scored)
    assert set(analysis["misinformation_effects"]) == {
        "dual_store_gate",
        "full_context",
    }
    assert aggregate(scored)
