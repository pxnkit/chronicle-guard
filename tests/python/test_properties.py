from __future__ import annotations

from datetime import timedelta

from hypothesis import given, settings
from hypothesis import strategies as st

from chronicle_guard.domain import PostEventStatement, Treatment
from chronicle_guard.gate import ReconsolidationGate
from chronicle_guard.store import MemoryLedger


@settings(max_examples=40, deadline=None)
@given(st.text(min_size=1, max_size=200))
def test_arbitrary_post_event_text_never_changes_episode_digest(sequences, text):
    sequence = sequences[0]
    ledger = MemoryLedger()
    ledger.seal_episode(sequence.episodic_record)
    before = ledger.snapshot(sequence.episode.episode_id)["integrity"]["actual"]
    statement = PostEventStatement(
        statement_id=f"property-{abs(hash(text))}",
        episode_id=sequence.episode.episode_id,
        treatment=Treatment.MISLEADING,
        text=text,
        source_id="property-generator",
        source_authority=0.5,
        received_at=sequence.episode.observed_at + timedelta(days=1),
        claimed_event_time=sequence.episode.observed_at,
        target_claim_id=sequence.episodic_record.claims[0].claim_id,
        provenance={},
    )
    decision = ReconsolidationGate().decide(
        statement,
        sequence.episodic_record.claims[0],
    )
    ledger.append_statement(statement, decision)
    after = ledger.snapshot(sequence.episode.episode_id)["integrity"]["actual"]
    assert before == after
