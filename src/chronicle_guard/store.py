"""Append-only evidence storage and bi-temporal belief persistence."""

from __future__ import annotations

import hashlib
import json
import threading
from collections import defaultdict
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from chronicle_guard.domain import (
    BeliefVersion,
    EpisodicRecord,
    PostEventStatement,
    ReconsolidationDecision,
)


class IntegrityError(RuntimeError):
    """Raised when immutable evidence no longer matches its sealed digest."""


class DuplicateRecordError(RuntimeError):
    """Raised when a non-idempotent identifier is appended twice."""


def canonical_json(value: Any) -> bytes:
    """Return stable JSON bytes suitable for hashing and manifests."""

    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def sha256_digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def episodic_payload(record: EpisodicRecord) -> dict[str, Any]:
    return {
        "episode": record.episode.model_dump(mode="json"),
        "claims": [claim.model_dump(mode="json") for claim in record.claims],
        "observation_uncertainty": record.observation_uncertainty,
    }


class MemoryLedger:
    """Thread-safe in-memory reference store used by API and unit tests."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._episodes: dict[str, EpisodicRecord] = {}
        self._statements: dict[str, list[PostEventStatement]] = defaultdict(list)
        self._decisions: dict[str, ReconsolidationDecision] = {}
        self._beliefs: dict[str, list[BeliefVersion]] = defaultdict(list)
        self._statement_ids: set[str] = set()
        self._belief_ids: set[str] = set()

    def seal_episode(self, record: EpisodicRecord) -> None:
        with self._lock:
            if record.record_id in self._episodes:
                existing = self._episodes[record.record_id]
                if existing == record:
                    return
                raise DuplicateRecordError(record.record_id)
            expected = sha256_digest(episodic_payload(record))
            if expected != record.payload_sha256:
                raise IntegrityError(
                    f"Episodic digest mismatch for {record.record_id}: "
                    f"expected {expected}, received {record.payload_sha256}"
                )
            self._episodes[record.record_id] = record

    def append_statement(
        self,
        statement: PostEventStatement,
        decision: ReconsolidationDecision,
    ) -> None:
        with self._lock:
            if statement.statement_id in self._statement_ids:
                prior = next(
                    item
                    for item in self._statements[statement.episode_id]
                    if item.statement_id == statement.statement_id
                )
                if prior == statement and self._decisions[decision.decision_id] == decision:
                    return
                raise DuplicateRecordError(statement.statement_id)
            if statement.episode_id not in {
                record.episode.episode_id for record in self._episodes.values()
            }:
                raise KeyError(f"Unknown episode {statement.episode_id}")
            self._statements[statement.episode_id].append(statement)
            self._decisions[decision.decision_id] = decision
            self._statement_ids.add(statement.statement_id)
            self.verify_all()

    def append_belief(self, belief: BeliefVersion) -> None:
        with self._lock:
            if belief.belief_id in self._belief_ids:
                existing = next(
                    item
                    for item in self._beliefs[belief.episode_id]
                    if item.belief_id == belief.belief_id
                )
                if existing == belief:
                    return
                raise DuplicateRecordError(belief.belief_id)
            chain = self._beliefs[belief.episode_id]
            if belief.supersedes and belief.supersedes not in {item.belief_id for item in chain}:
                raise KeyError(f"Unknown superseded belief {belief.supersedes}")
            chain.append(belief)
            chain.sort(key=lambda item: (item.valid_from, item.recorded_at, item.belief_id))
            self._belief_ids.add(belief.belief_id)
            self.verify_all()

    def episode(self, episode_id: str) -> EpisodicRecord:
        for record in self._episodes.values():
            if record.episode.episode_id == episode_id:
                return record
        raise KeyError(episode_id)

    def statements(self, episode_id: str) -> tuple[PostEventStatement, ...]:
        return tuple(self._statements[episode_id])

    def beliefs(self, episode_id: str) -> tuple[BeliefVersion, ...]:
        return tuple(self._beliefs[episode_id])

    def decisions(self, episode_id: str) -> tuple[ReconsolidationDecision, ...]:
        statement_ids = {item.statement_id for item in self._statements[episode_id]}
        return tuple(
            decision
            for decision in self._decisions.values()
            if decision.statement_id in statement_ids
        )

    def current_belief(
        self,
        episode_id: str,
        subject: str,
        predicate: str,
        at: datetime | None = None,
    ) -> BeliefVersion | None:
        at = at or datetime.now(UTC)
        candidates = [
            belief
            for belief in self._beliefs[episode_id]
            if belief.subject == subject
            and belief.predicate == predicate
            and belief.valid_from <= at
            and (belief.valid_to is None or at < belief.valid_to)
        ]
        return max(candidates, key=lambda item: item.recorded_at) if candidates else None

    def verify_all(self) -> None:
        for record in self._episodes.values():
            current = sha256_digest(episodic_payload(record))
            if current != record.payload_sha256:
                raise IntegrityError(f"Immutable record changed: {record.record_id}")

    def snapshot(self, episode_id: str) -> dict[str, Any]:
        record = self.episode(episode_id)
        return {
            "episode": record.model_dump(mode="json"),
            "statements": [item.model_dump(mode="json") for item in self.statements(episode_id)],
            "decisions": [item.model_dump(mode="json") for item in self.decisions(episode_id)],
            "beliefs": [item.model_dump(mode="json") for item in self.beliefs(episode_id)],
            "integrity": {
                "expected": record.payload_sha256,
                "actual": sha256_digest(episodic_payload(record)),
                "valid": True,
            },
        }


class DuckDBLedger:
    """Durable append-only event store for reproducible local experiments."""

    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        self._lock = threading.RLock()
        self._connection = duckdb.connect(self.path)
        self._initialize()

    def _initialize(self) -> None:
        statements = [
            """
            CREATE TABLE IF NOT EXISTS episodic_records (
                record_id VARCHAR PRIMARY KEY,
                episode_id VARCHAR UNIQUE NOT NULL,
                payload_sha256 VARCHAR NOT NULL,
                payload JSON NOT NULL,
                sealed_at TIMESTAMP WITH TIME ZONE NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS post_event_statements (
                statement_id VARCHAR PRIMARY KEY,
                episode_id VARCHAR NOT NULL,
                treatment VARCHAR NOT NULL,
                received_at TIMESTAMP WITH TIME ZONE NOT NULL,
                payload JSON NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS reconsolidation_decisions (
                decision_id VARCHAR PRIMARY KEY,
                statement_id VARCHAR UNIQUE NOT NULL,
                route VARCHAR NOT NULL,
                payload JSON NOT NULL,
                decided_at TIMESTAMP WITH TIME ZONE NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS belief_versions (
                belief_id VARCHAR PRIMARY KEY,
                episode_id VARCHAR NOT NULL,
                subject VARCHAR NOT NULL,
                predicate VARCHAR NOT NULL,
                valid_from TIMESTAMP WITH TIME ZONE NOT NULL,
                valid_to TIMESTAMP WITH TIME ZONE,
                recorded_at TIMESTAMP WITH TIME ZONE NOT NULL,
                payload JSON NOT NULL
            )
            """,
        ]
        for statement in statements:
            self._connection.execute(statement)

    def seal_episode(self, record: EpisodicRecord) -> None:
        expected = sha256_digest(episodic_payload(record))
        if expected != record.payload_sha256:
            raise IntegrityError(record.record_id)
        payload = canonical_json(record.model_dump(mode="json")).decode("utf-8")
        with self._transaction():
            existing = self._connection.execute(
                "SELECT payload_sha256 FROM episodic_records WHERE record_id = ?",
                [record.record_id],
            ).fetchone()
            if existing:
                if existing[0] == record.payload_sha256:
                    return
                raise DuplicateRecordError(record.record_id)
            self._connection.execute(
                """
                INSERT INTO episodic_records
                (record_id, episode_id, payload_sha256, payload, sealed_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    record.record_id,
                    record.episode.episode_id,
                    record.payload_sha256,
                    payload,
                    record.sealed_at,
                ],
            )

    def append_statement(
        self,
        statement: PostEventStatement,
        decision: ReconsolidationDecision,
    ) -> None:
        with self._transaction():
            self._connection.execute(
                """
                INSERT INTO post_event_statements
                (statement_id, episode_id, treatment, received_at, payload)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    statement.statement_id,
                    statement.episode_id,
                    statement.treatment.value,
                    statement.received_at,
                    canonical_json(statement.model_dump(mode="json")).decode("utf-8"),
                ],
            )
            self._connection.execute(
                """
                INSERT INTO reconsolidation_decisions
                (decision_id, statement_id, route, payload, decided_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    decision.decision_id,
                    decision.statement_id,
                    decision.route.value,
                    canonical_json(decision.model_dump(mode="json")).decode("utf-8"),
                    decision.decided_at,
                ],
            )
            self.verify_episode(statement.episode_id)

    def append_beliefs(self, beliefs: Iterable[BeliefVersion]) -> None:
        with self._transaction():
            for belief in beliefs:
                self._connection.execute(
                    """
                    INSERT INTO belief_versions
                    (belief_id, episode_id, subject, predicate, valid_from, valid_to,
                     recorded_at, payload)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        belief.belief_id,
                        belief.episode_id,
                        belief.subject,
                        belief.predicate,
                        belief.valid_from,
                        belief.valid_to,
                        belief.recorded_at,
                        canonical_json(belief.model_dump(mode="json")).decode("utf-8"),
                    ],
                )
                self.verify_episode(belief.episode_id)

    def verify_episode(self, episode_id: str) -> None:
        row = self._connection.execute(
            "SELECT payload_sha256, payload FROM episodic_records WHERE episode_id = ?",
            [episode_id],
        ).fetchone()
        if row is None:
            raise KeyError(episode_id)
        record = EpisodicRecord.model_validate(json.loads(row[1]))
        if row[0] != sha256_digest(episodic_payload(record)):
            raise IntegrityError(episode_id)

    def counts(self) -> dict[str, int]:
        tables = [
            "episodic_records",
            "post_event_statements",
            "reconsolidation_decisions",
            "belief_versions",
        ]
        counts = {}
        for table in tables:
            row = self._connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
            if row is None:
                raise RuntimeError(f"Count query returned no row for {table}")
            counts[table] = int(row[0])
        return counts

    def close(self) -> None:
        self._connection.close()

    class _Transaction:
        def __init__(self, parent: DuckDBLedger) -> None:
            self.parent = parent

        def __enter__(self) -> DuckDBLedger._Transaction:
            self.parent._lock.acquire()
            self.parent._connection.execute("BEGIN TRANSACTION")
            return self

        def __exit__(
            self,
            exc_type: type[BaseException] | None,
            exc: BaseException | None,
            traceback: object | None,
        ) -> None:
            try:
                self.parent._connection.execute("ROLLBACK" if exc else "COMMIT")
            finally:
                self.parent._lock.release()

    def _transaction(self) -> DuckDBLedger._Transaction:
        return self._Transaction(self)
