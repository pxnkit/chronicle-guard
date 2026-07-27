from __future__ import annotations

from datetime import timedelta

import pytest
from duckdb import ConstraintException

from chronicle_guard.domain import PostEventStatement, Treatment
from chronicle_guard.gate import ReconsolidationGate
from chronicle_guard.store import DuckDBLedger, MemoryLedger, sha256_digest


def test_store_a_digest_never_changes_after_post_event_input(sequences):
    sequence = sequences[0]
    ledger = MemoryLedger()
    ledger.seal_episode(sequence.episodic_record)
    before = ledger.snapshot(sequence.episode.episode_id)["integrity"]["actual"]
    claim = sequence.episodic_record.claims[0]
    for index in range(25):
        statement = PostEventStatement(
            statement_id=f"adversarial-{index}",
            episode_id=sequence.episode.episode_id,
            treatment=Treatment.MISLEADING,
            text=f"Report {index} says the original value was false",
            source_id=f"copied-source-{index}",
            source_authority=0.8,
            repetition_index=index + 1,
            received_at=sequence.episode.observed_at + timedelta(days=index + 1),
            claimed_event_time=sequence.episode.observed_at,
            target_claim_id=claim.claim_id,
            provenance={"extracted_value": "false"},
        )
        decision = ReconsolidationGate().decide(statement, claim, "false")
        ledger.append_statement(statement, decision)
    after = ledger.snapshot(sequence.episode.episode_id)["integrity"]["actual"]
    assert before == after == sequence.episodic_record.payload_sha256


def test_idempotent_episode_seal_is_safe(sequences):
    ledger = MemoryLedger()
    record = sequences[0].episodic_record
    ledger.seal_episode(record)
    ledger.seal_episode(record)
    assert ledger.episode(record.episode.episode_id) == record


def test_duckdb_transaction_rolls_back_on_duplicate_decision(sequences, tmp_path):
    ledger = DuckDBLedger(tmp_path / "memory.duckdb")
    sequence = sequences[0]
    ledger.seal_episode(sequence.episodic_record)
    statement = sequence.statements[0]
    claim = sequence.episodic_record.claims[0]
    decision = ReconsolidationGate().decide(statement, claim)
    ledger.append_statement(statement, decision)
    with pytest.raises(ConstraintException):
        ledger.append_statement(statement, decision)
    counts = ledger.counts()
    assert counts["post_event_statements"] == 1
    assert counts["reconsolidation_decisions"] == 1
    ledger.verify_episode(sequence.episode.episode_id)
    ledger.close()


def test_canonical_digest_is_order_independent_for_mappings():
    assert sha256_digest({"a": 1, "b": 2}) == sha256_digest({"b": 2, "a": 1})
