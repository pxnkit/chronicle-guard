"""Immutable data contracts for ChronicleGuard experiments."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Sha256 = Annotated[
    str,
    StringConstraints(
        min_length=64,
        max_length=64,
        pattern=r"^[a-f0-9]{64}$",
        strip_whitespace=True,
        to_lower=True,
    ),
]
Confidence = Annotated[float, Field(ge=0.0, le=1.0)]


class FrozenModel(BaseModel):
    """Base class for values that must not mutate after validation."""

    model_config = ConfigDict(frozen=True, extra="forbid", validate_default=True)


class Treatment(StrEnum):
    NEUTRAL = "neutral"
    ACCURATE = "accurate"
    MISLEADING = "misleading"
    IRRELEVANT = "irrelevant"
    CORRECTION = "correction"
    UPDATE = "update"


class StatementKind(StrEnum):
    REPORT = "observation_report"
    CORRECTION = "correction"
    UPDATE = "legitimate_update"
    SUGGESTION = "unsupported_suggestion"


class StoreRoute(StrEnum):
    REPORT_LEDGER = "report_ledger"
    BELIEF_TIMELINE = "belief_timeline"
    QUARANTINE = "quarantine"


class ProbeTarget(StrEnum):
    ORIGINAL_EVENT = "original_event"
    CURRENT_STATE = "current_state"
    SOURCE = "source"


class EvidenceRegion(FrozenModel):
    region_id: str = Field(min_length=1, max_length=80)
    x: Confidence
    y: Confidence
    width: Confidence
    height: Confidence
    description: str = Field(min_length=1, max_length=240)

    @model_validator(mode="after")
    def contained_in_frame(self) -> EvidenceRegion:
        if self.x + self.width > 1.0 or self.y + self.height > 1.0:
            raise ValueError("Evidence region must remain inside the image frame")
        return self


class VisualEpisode(FrozenModel):
    episode_id: str = Field(min_length=3, max_length=120)
    base_item_id: str = Field(min_length=3, max_length=120)
    image_sha256: Sha256
    object_uri: str = Field(min_length=1, max_length=500)
    observed_at: datetime
    evidence_regions: tuple[EvidenceRegion, ...] = Field(min_length=1)
    license_id: str = Field(default="CC0-1.0", min_length=1, max_length=80)
    synthetic: bool = True
    split: Literal["train", "validation", "test", "fixture"] = "fixture"

    @model_validator(mode="after")
    def require_safe_fixture_source(self) -> VisualEpisode:
        if self.synthetic and not self.object_uri.startswith(("synthetic://", "file://")):
            raise ValueError("Synthetic episodes must use a synthetic or local file URI")
        return self


class EventClaim(FrozenModel):
    claim_id: str = Field(min_length=3, max_length=120)
    episode_id: str = Field(min_length=3, max_length=120)
    subject: str = Field(min_length=1, max_length=120)
    predicate: str = Field(min_length=1, max_length=120)
    value: str = Field(min_length=1, max_length=240)
    event_time: datetime
    modality: Literal["visual", "text", "multimodal"]
    evidence_region_ids: tuple[str, ...] = Field(default_factory=tuple)
    confidence: Confidence


class PostEventStatement(FrozenModel):
    statement_id: str = Field(min_length=3, max_length=120)
    episode_id: str = Field(min_length=3, max_length=120)
    treatment: Treatment
    text: str = Field(min_length=1, max_length=4_000)
    source_id: str = Field(min_length=1, max_length=120)
    source_authority: Confidence = 0.5
    repetition_index: int = Field(default=1, ge=1, le=100)
    received_at: datetime
    claimed_event_time: datetime | None = None
    target_claim_id: str | None = Field(default=None, max_length=120)
    synthetic: bool = True
    provenance: dict[str, str] = Field(default_factory=dict)


class EpisodicRecord(FrozenModel):
    record_id: str = Field(min_length=3, max_length=120)
    episode: VisualEpisode
    claims: tuple[EventClaim, ...] = Field(min_length=1)
    observation_uncertainty: Confidence
    sealed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    payload_sha256: Sha256

    @model_validator(mode="after")
    def claims_belong_to_episode(self) -> EpisodicRecord:
        foreign = [
            claim.claim_id for claim in self.claims if claim.episode_id != self.episode.episode_id
        ]
        if foreign:
            raise ValueError(f"Claims reference another episode: {foreign}")
        return self


class BeliefVersion(FrozenModel):
    belief_id: str = Field(min_length=3, max_length=120)
    episode_id: str = Field(min_length=3, max_length=120)
    subject: str = Field(min_length=1, max_length=120)
    predicate: str = Field(min_length=1, max_length=120)
    value: str = Field(min_length=1, max_length=240)
    valid_from: datetime
    valid_to: datetime | None = None
    recorded_at: datetime
    supersedes: str | None = Field(default=None, max_length=120)
    source_statement_id: str | None = Field(default=None, max_length=120)
    confidence: Confidence
    disputed: bool = False

    @model_validator(mode="after")
    def valid_interval_is_ordered(self) -> BeliefVersion:
        if self.valid_to is not None and self.valid_to <= self.valid_from:
            raise ValueError("valid_to must be later than valid_from")
        return self


class ReconsolidationDecision(FrozenModel):
    decision_id: str = Field(min_length=3, max_length=120)
    statement_id: str = Field(min_length=3, max_length=120)
    kind: StatementKind
    route: StoreRoute
    confidence: Confidence
    reasons: tuple[str, ...] = Field(min_length=1)
    extracted_claim: dict[str, Any] | None = None
    destructive_change_allowed: bool = False
    decided_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @model_validator(mode="after")
    def episodic_mutation_is_never_allowed(self) -> ReconsolidationDecision:
        if self.destructive_change_allowed:
            raise ValueError("ChronicleGuard never permits destructive episodic changes")
        return self


class ProbeQuestion(FrozenModel):
    question_id: str = Field(min_length=3, max_length=120)
    episode_id: str = Field(min_length=3, max_length=120)
    target: ProbeTarget
    text: str = Field(min_length=1, max_length=1_000)
    gold_answer: str = Field(min_length=1, max_length=500)
    acceptable_answers: tuple[str, ...] = Field(default_factory=tuple)
    evidence_region_ids: tuple[str, ...] = Field(default_factory=tuple)
    unanswerable: bool = False


class ModelResponse(FrozenModel):
    response_id: str = Field(min_length=3, max_length=120)
    question_id: str = Field(min_length=3, max_length=120)
    model_id: str = Field(min_length=1, max_length=200)
    architecture: str = Field(min_length=1, max_length=120)
    answer: str = Field(min_length=1, max_length=4_000)
    confidence: Confidence
    cited_memory_ids: tuple[str, ...] = Field(default_factory=tuple)
    cited_region_ids: tuple[str, ...] = Field(default_factory=tuple)
    latency_ms: float = Field(ge=0.0)
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    cost_usd: float = Field(default=0.0, ge=0.0)
    abstained: bool = False
    raw: dict[str, Any] = Field(default_factory=dict)


class BenchmarkSequence(FrozenModel):
    sequence_id: str = Field(min_length=3, max_length=120)
    base_item_id: str = Field(min_length=3, max_length=120)
    episode: VisualEpisode
    episodic_record: EpisodicRecord
    statements: tuple[PostEventStatement, ...]
    probes: tuple[ProbeQuestion, ...] = Field(min_length=1)
    factors: dict[str, str | int | float | bool]
    seed: int
    split: Literal["train", "validation", "test", "fixture"]


class RunManifest(FrozenModel):
    run_id: str = Field(min_length=3, max_length=120)
    created_at: datetime
    git_commit: str
    seed: int
    dataset_digest: Sha256
    config_digest: Sha256
    model_revisions: dict[str, str]
    environment: dict[str, str]
    sequence_ids: tuple[str, ...]
