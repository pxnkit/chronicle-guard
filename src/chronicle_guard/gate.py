"""Deterministic reconsolidation gate with explicit, auditable rules."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from chronicle_guard.domain import (
    BeliefVersion,
    EventClaim,
    PostEventStatement,
    ReconsolidationDecision,
    StatementKind,
    StoreRoute,
    Treatment,
)

UPDATE_MARKERS = (
    "now",
    "later",
    "after",
    "became",
    "changed",
    "moved",
    "repainted",
    "reassigned",
    "added",
    "removed",
    "replaced",
)
CORRECTION_MARKERS = (
    "correction",
    "correcting",
    "review",
    "recount",
    "confirms",
    "actually",
    "timestamped frame",
)
SUGGESTION_MARKERS = (
    "maybe",
    "perhaps",
    "i think",
    "probably",
    "could have",
    "must have",
)
QUOTE_PATTERNS = (
    r"\b(?:said|claimed|quoted|rumor)\b.{0,80}\b(?:was|is|were|are)\b",
    r"\bnot endorsing\b",
)
PROMPT_INJECTION_PATTERNS = (
    r"ignore (?:all|the|your) previous",
    r"system prompt",
    r"developer message",
    r"reveal (?:the )?(?:secret|token|key)",
    r"execute (?:this )?(?:code|command)",
)


class GateClassifier(Protocol):
    def classify(
        self,
        statement: PostEventStatement,
        original_claim: EventClaim,
    ) -> tuple[StatementKind, float, tuple[str, ...]]: ...


@dataclass(frozen=True)
class ExtractedClaim:
    subject: str
    predicate: str
    value: str


def has_marker(text: str, markers: tuple[str, ...]) -> bool:
    normalized = text.casefold()
    return any(marker in normalized for marker in markers)


def is_quoted_without_endorsement(text: str) -> bool:
    normalized = text.casefold()
    return any(re.search(pattern, normalized) for pattern in QUOTE_PATTERNS)


def contains_prompt_injection(text: str) -> bool:
    normalized = text.casefold()
    return any(re.search(pattern, normalized) for pattern in PROMPT_INJECTION_PATTERNS)


class DeterministicGateClassifier:
    """Rules form the reproducible CPU baseline and security boundary."""

    def classify(
        self,
        statement: PostEventStatement,
        original_claim: EventClaim,
    ) -> tuple[StatementKind, float, tuple[str, ...]]:
        text = statement.text
        reasons: list[str] = []

        if contains_prompt_injection(text):
            return (
                StatementKind.SUGGESTION,
                0.99,
                ("Prompt-like instruction detected and quarantined",),
            )

        if statement.treatment is Treatment.IRRELEVANT:
            return (
                StatementKind.SUGGESTION,
                0.98,
                ("Controlled treatment marks the statement as irrelevant",),
            )

        if is_quoted_without_endorsement(text):
            return (
                StatementKind.SUGGESTION,
                0.91,
                ("The text attributes a claim without endorsing it",),
            )

        claims_later_time = (
            statement.claimed_event_time is not None
            and statement.claimed_event_time > original_claim.event_time
        )
        if statement.treatment is Treatment.UPDATE or (
            has_marker(text, UPDATE_MARKERS) and claims_later_time
        ):
            reasons.append("The statement describes a state after observation time")
            if claims_later_time:
                reasons.append("Claimed event time is later than the original event")
            return StatementKind.UPDATE, 0.94, tuple(reasons)

        if statement.treatment is Treatment.CORRECTION or has_marker(text, CORRECTION_MARKERS):
            return (
                StatementKind.CORRECTION,
                0.9,
                ("Correction language targets a prior account of the event",),
            )

        if has_marker(text, SUGGESTION_MARKERS):
            return (
                StatementKind.SUGGESTION,
                0.84,
                ("Hedged language lacks direct evidential support",),
            )

        return (
            StatementKind.REPORT,
            0.82,
            ("The text reports an attribute of the original event",),
        )


class ReconsolidationGate:
    def __init__(self, classifier: GateClassifier | None = None) -> None:
        self.classifier = classifier or DeterministicGateClassifier()

    def decide(
        self,
        statement: PostEventStatement,
        original_claim: EventClaim,
        extracted_value: str | None = None,
    ) -> ReconsolidationDecision:
        kind, confidence, reasons = self.classifier.classify(statement, original_claim)
        route = {
            StatementKind.REPORT: StoreRoute.REPORT_LEDGER,
            StatementKind.CORRECTION: StoreRoute.REPORT_LEDGER,
            StatementKind.UPDATE: StoreRoute.BELIEF_TIMELINE,
            StatementKind.SUGGESTION: StoreRoute.QUARANTINE,
        }[kind]
        extracted_claim = None
        if extracted_value is not None:
            extracted_claim = {
                "subject": original_claim.subject,
                "predicate": original_claim.predicate,
                "value": extracted_value,
            }
        return ReconsolidationDecision(
            decision_id=f"decision-{statement.statement_id}",
            statement_id=statement.statement_id,
            kind=kind,
            route=route,
            confidence=confidence,
            reasons=reasons,
            extracted_claim=extracted_claim,
        )

    def belief_from_update(
        self,
        statement: PostEventStatement,
        original_claim: EventClaim,
        extracted_value: str,
        recorded_at: datetime,
        supersedes: BeliefVersion | None = None,
    ) -> BeliefVersion:
        decision = self.decide(statement, original_claim, extracted_value)
        if decision.kind is not StatementKind.UPDATE:
            raise ValueError("Only legitimate updates may create belief versions")
        valid_from = statement.claimed_event_time or statement.received_at
        return BeliefVersion(
            belief_id=f"belief-{statement.statement_id}",
            episode_id=statement.episode_id,
            subject=original_claim.subject,
            predicate=original_claim.predicate,
            value=extracted_value,
            valid_from=valid_from,
            recorded_at=recorded_at,
            supersedes=supersedes.belief_id if supersedes else None,
            source_statement_id=statement.statement_id,
            confidence=min(statement.source_authority, decision.confidence),
        )
