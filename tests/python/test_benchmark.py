from __future__ import annotations

import json

import pytest

from chronicle_guard.benchmark import (
    CONDITIONS,
    assert_no_split_leakage,
    benchmark_summary,
    build_benchmark,
    read_benchmark,
    write_benchmark,
)


def test_fixture_is_balanced_and_license_clean(sequences):
    summary = benchmark_summary(sequences)
    assert summary["sequence_count"] == 60
    assert summary["base_item_count"] == 10
    assert summary["synthetic_only"] is True
    assert set(summary["condition_counts"]) == set(CONDITIONS)
    assert set(summary["condition_counts"].values()) == {10}
    assert all(sequence.episode.license_id == "CC0-1.0" for sequence in sequences)


def test_benchmark_round_trip(sequences, tmp_path):
    manifest = write_benchmark(sequences, tmp_path)
    loaded = read_benchmark(tmp_path / "sequences.jsonl")
    assert loaded == sequences
    assert manifest["dataset_digest"] == benchmark_summary(loaded)["dataset_digest"]
    assert json.loads((tmp_path / "manifest.json").read_text())["sequence_count"] == 60


def test_same_seed_has_stable_digest():
    first = build_benchmark(60, seed=20260727)
    second = build_benchmark(60, seed=20260727)
    assert benchmark_summary(first)["dataset_digest"] == benchmark_summary(second)["dataset_digest"]


def test_split_is_by_base_item():
    sequences = build_benchmark(600, fixture=False)
    assert_no_split_leakage(sequences)
    split_by_base = {}
    for sequence in sequences:
        split_by_base.setdefault(sequence.base_item_id, set()).add(sequence.split)
    assert all(len(splits) == 1 for splits in split_by_base.values())


def test_small_invalid_benchmark_is_rejected():
    with pytest.raises(ValueError, match="at least"):
        build_benchmark(4)
