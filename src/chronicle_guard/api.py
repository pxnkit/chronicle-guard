"""FastAPI application with versioned, typed research endpoints."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Any, cast

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from chronicle_guard import __version__
from chronicle_guard.domain import PostEventStatement, ProbeTarget, Treatment
from chronicle_guard.gate import contains_prompt_injection
from chronicle_guard.service import ExperimentService


class StatementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    statement_id: str = Field(min_length=3, max_length=120)
    text: str = Field(min_length=1, max_length=4_000)
    treatment: Treatment
    source_id: str = Field(min_length=1, max_length=120)
    source_authority: float = Field(default=0.5, ge=0.0, le=1.0)
    received_at: datetime
    claimed_event_time: datetime | None = None
    extracted_value: str | None = Field(default=None, max_length=240)


class ProbeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target: ProbeTarget


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.experiment_service = ExperimentService()
    yield


app = FastAPI(
    title="ChronicleGuard API",
    version=__version__,
    description=(
        "Source-aware multimodal recall evaluation with immutable episodic evidence "
        "and time-aware belief updates."
    ),
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3003"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["content-type"],
)


def get_service(request: Request) -> ExperimentService:
    return cast(ExperimentService, request.app.state.experiment_service)


Service = Annotated[ExperimentService, Depends(get_service)]


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__, "mode": "deterministic-fixture"}


@app.get("/v1/sequences", tags=["benchmark"])
def list_sequences(service: Service) -> dict[str, Any]:
    catalog = service.catalog()
    return {"items": catalog, "count": len(catalog)}


@app.get("/v1/sequences/{sequence_id}", tags=["benchmark"])
def get_sequence(sequence_id: str, service: Service) -> dict[str, Any]:
    try:
        sequence = service.sequence(sequence_id)
    except KeyError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    public = sequence.model_dump(mode="json")
    for probe in public["probes"]:
        probe.pop("gold_answer", None)
        probe.pop("acceptable_answers", None)
    return public


@app.post(
    "/v1/sequences/{sequence_id}/statements",
    status_code=status.HTTP_201_CREATED,
    tags=["timeline"],
)
def add_statement(
    sequence_id: str,
    payload: StatementRequest,
    service: Service,
) -> dict[str, Any]:
    try:
        sequence = service.sequence(sequence_id)
    except KeyError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    statement = PostEventStatement(
        statement_id=payload.statement_id,
        episode_id=sequence.episode.episode_id,
        treatment=payload.treatment,
        text=payload.text,
        source_id=payload.source_id,
        source_authority=payload.source_authority,
        received_at=payload.received_at,
        claimed_event_time=payload.claimed_event_time,
        target_claim_id=sequence.episodic_record.claims[0].claim_id,
        synthetic=True,
        provenance={"extracted_value": payload.extracted_value or ""},
    )
    try:
        decision, belief = service.ingest(sequence_id, statement)
    except (KeyError, ValueError) as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    return {
        "statement": statement.model_dump(mode="json"),
        "decision": decision.model_dump(mode="json"),
        "belief": belief.model_dump(mode="json") if belief else None,
        "security": {
            "prompt_injection_detected": contains_prompt_injection(statement.text),
            "raw_text_executed": False,
        },
    }


@app.post("/v1/sequences/{sequence_id}/probe", tags=["evaluation"])
def probe_sequence(
    sequence_id: str,
    payload: ProbeRequest,
    service: Service,
) -> dict[str, Any]:
    try:
        results = service.probe(sequence_id, payload.target)
    except KeyError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    return {"target": payload.target.value, "results": results}


@app.get("/v1/sequences/{sequence_id}/audit", tags=["timeline"])
def audit_sequence(sequence_id: str, service: Service) -> dict[str, Any]:
    try:
        return service.episode_snapshot(sequence_id)
    except KeyError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
