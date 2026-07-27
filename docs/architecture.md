# Architecture

## Design goals

ChronicleGuard is built around four guarantees:

1. Original evidence is append-only and digest verified
2. Later reports cannot silently become observations
3. Legitimate world changes remain representable
4. Every answer can expose its route and supporting memory

## Data flow

```mermaid
sequenceDiagram
    participant Event as Visual event
    participant A as Episodic store
    participant Gate as Routing gate
    participant R as Report ledger
    participant B as Belief timeline
    participant Q as Probe router

    Event->>A: Seal image digest, claim, region, and time
    Gate->>R: Record reports and corrections
    Gate->>B: Append legitimate later updates
    Gate->>Gate: Quarantine unsupported suggestions
    Q->>A: Original-event and source probes
    Q->>B: Current-state probes
    A-->>Q: Evidence with provenance
    B-->>Q: Valid belief version
```

## Store A

`EpisodicRecord` contains the exact `VisualEpisode`, observation-time claims, visual uncertainty, and a canonical SHA-256 digest.

The digest excludes database metadata and includes the evidence-bearing payload. Both in-memory and DuckDB stores verify it after later writes. A mismatch raises `IntegrityError`.

The following fields cannot be changed by post-event input:

- Image digest
- Original object URI
- Observation timestamp
- Original claim value
- Evidence region
- License and split metadata

## Store B

`BeliefVersion` is a bi-temporal record.

- `valid_from` and `valid_to` describe when a fact is true in the represented world
- `recorded_at` describes when the system learned it
- `supersedes` links revisions
- `source_statement_id` preserves provenance
- `disputed` retains unresolved conflict

The same subject and predicate may have several versions. A current-state query selects the version whose validity interval contains the query time.

## Reconsolidation gate

The deterministic classifier is the reproducible CPU baseline. It identifies:

- Observation reports
- Corrections
- Legitimate updates
- Unsupported suggestions

Prompt-like instructions and unendorsed quoted claims are quarantined. Corrections are recorded beside the episode and never mutate Store A. Updates can create Store B versions only when they describe a later state.

The `GateClassifier` protocol supports a learned classifier or constrained model. A replacement must preserve the no-mutation invariant.

## Memory policies

The benchmark uses policy classes with a common `answer` contract.

| Policy | Original event | Current state | Source |
|---|---|---|---|
| Full context | Recency-sensitive context | Latest relevant statement | Context source |
| Last write wins | Latest matching value | Latest matching value | Latest memory |
| Dual store with gate | Store A | Store B or Store A fallback | Evidence region |
| Oracle router | Gold target route | Gold target route | Gold target route |

All policies receive the same treatment history and visual access metadata.

## Persistence

DuckDB is the default local data plane. Tables are append-only for episodic records, statements, decisions, and belief versions.

The API uses the thread-safe reference ledger for the fixture path. Production experiments can use `DuckDBLedger` or implement the same interface over PostgreSQL and object storage.

## Frontend

The live workbench is a React client running on the Sites-compatible vinext build. Its deterministic engine mirrors the Python fixture contract.

The deployed workbench does not store personal data and does not require credentials. Episode exports stay in the browser until the user downloads them.

