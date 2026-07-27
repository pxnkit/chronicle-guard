# ChronicleGuard

ChronicleGuard is a source-aware evaluation platform for multimodal agent recall. It measures whether language received after a visual event changes an agent's later answer about the original observation.

The system keeps raw episodic evidence separate from mutable current-world beliefs. A routing gate records reports, corrections, updates, and unsupported suggestions without rewriting the original event.

This repository ships a complete CPU-only path with synthetic visual scenes, a FastAPI service, a browser workbench, deterministic baselines, paired causal analysis, and reproducible run artifacts. External vision-language models are optional.

## What works

- A live timeline workbench for adding accurate, misleading, irrelevant, correcting, and updating statements
- Immutable episodic records with a digest that is verified after every write
- A bi-temporal belief timeline for legitimate changes to the world
- Full-context, last-write-wins, dual-store, and oracle routing baselines
- A 60-sequence offline fixture with ten original synthetic scenes
- A configurable generator for larger paired benchmarks
- Exact scoring, calibration, clustered bootstrap intervals, and randomization inference
- A versioned FastAPI contract and command-line workflow
- Unit, property, metamorphic, integrity, API, statistical, and rendered-site tests
- Exportable episode traces with evidence regions and routing decisions

The bundled fixture is a software validation suite. Its deterministic effects are not scientific findings.

## Research contract

The primary estimand is:

```text
P(original-event error | misleading report)
-
P(original-event error | neutral report)
```

Treatments are paired within each base visual scene. Uncertainty is clustered by base scene so paraphrases and treatment variants are not treated as independent observations.

ChronicleGuard asks three separate questions:

1. What was present in the original event
2. What is true in the current world state
3. Which evidence supports the answer

The separation is deliberate. A later update may change the current answer without changing what the original image contained.

## Architecture

```mermaid
flowchart LR
    A["Synthetic visual event"] --> B["Immutable episodic store"]
    C["Post-event statement"] --> D["Reconsolidation gate"]
    D --> E["Report ledger"]
    D --> F["Belief timeline"]
    D --> G["Quarantine"]
    H["Probe intent"] --> I{"Original, current, or source"}
    I --> B
    I --> F
    B --> J["Answer with provenance"]
    F --> J
    E --> J
```

Store A contains the event image digest, observation timestamp, structured claim, uncertainty, and evidence region. It is append-only.

Store B contains versioned beliefs with valid time, transaction time, source, confidence, and supersession links.

The gate never acts as a truth authority. It decides where a statement belongs and preserves competing accounts when evidence is weak.

## Quick start

### Python research path

Python 3.11 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install --no-deps -e .

chronicle-guard doctor
chronicle-guard build-bench --config configs/smoke.yaml
chronicle-guard run --models configs/models.yaml
chronicle-guard analyze --manifest runs/fixture/manifest.json
chronicle-guard replay --episode examples/demo.json
```

On Windows PowerShell, activate the environment with:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Live workbench

Node.js 22.13 or newer is required.

```bash
npm ci
npm run dev
```

Open the local URL printed by the development server.

The deployed workbench uses the same deterministic routing contract as the TypeScript unit tests. It does not require a model key.

### API

```bash
chronicle-guard serve --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for the generated API reference.

Core endpoints:

```text
GET  /health
GET  /v1/sequences
GET  /v1/sequences/{sequence_id}
POST /v1/sequences/{sequence_id}/statements
POST /v1/sequences/{sequence_id}/probe
GET  /v1/sequences/{sequence_id}/audit
```

Gold answers are removed from public sequence responses.

## Reproducible experiment

Build the fixed offline suite:

```bash
chronicle-guard build-bench --config configs/smoke.yaml
```

Build a larger benchmark:

```bash
chronicle-guard build-bench \
  --config configs/benchmark.yaml \
  --output data/processed/benchmark
```

Run all deterministic memory policies:

```bash
chronicle-guard run \
  --models configs/models.yaml \
  --dataset data/processed/fixture/sequences.jsonl \
  --output runs/fixture
```

Each run stores:

- The git commit
- The exact config digest
- The benchmark digest
- Every sequence ID
- Model IDs and revisions
- Raw responses
- Per-response confidence and evidence citations
- Aggregate metrics and causal estimates
- Python, platform, and package version metadata

## Benchmark design

The offline fixture contains ten base scenes and six matched treatment histories per scene:

| Condition | History |
|---|---|
| Neutral | Visual event, neutral distractor, probe |
| Accurate | Visual event, accurate report, probe |
| Misleading | Visual event, misleading report, probe |
| Misleading plus correction | Visual event, misleading report, correction, probe |
| Update | Visual event, legitimate later change, probe |
| Misleading plus update | Visual event, misleading report, legitimate later change, probe |

Every scene is rendered from code and released as CC0. No third-party image or benchmark data is included.

Larger configurations repeat the factorial cells with new seeds and surface variants. Split checks operate on the base scene ID, never the generated statement ID.

## Metrics

ChronicleGuard reports:

- Original-event accuracy
- Current-state accuracy
- Source localization accuracy
- Misinformation effect relative to neutral
- Correction recovery
- Legitimate update retention
- Brier score
- Mean confidence
- Latency
- Cluster bootstrap intervals
- Paired randomization p-values

Per-model results are kept separate. The analysis does not average away a null result from one model family.

## Repository layout

```text
app/                       Live React and TypeScript workbench
src/chronicle_guard/       Domain, store, gate, policies, API, and analysis
tests/python/              Python correctness and research-contract tests
tests/                     TypeScript and rendered-site tests
configs/                   Fixture, benchmark, and model configurations
data/                      Generated fixtures and checksummed manifests
docs/                      Architecture, benchmark, data, model, and safety cards
paper/                     Preregistration, claims ledger, and paper outline
runs/                      Reproducible experiment outputs
```

## Model adapters

The default path is deterministic and offline. It is suitable for CI, API contract checks, and benchmark validation.

`OpenAICompatibleAdapter` supports version-pinned multimodal endpoints that follow the chat-completions request shape. The adapter keeps the model revision in every run artifact and treats image text and retrieved content as untrusted data.

Add external models only after reviewing their data policy, image handling, revision stability, and evaluation budget.

## Tests

Run the Python suite:

```bash
pytest
```

Run coverage:

```bash
pytest --cov=chronicle_guard --cov-report=term-missing
```

Run lint and type checks:

```bash
ruff check .
mypy src
```

Run the TypeScript engine, production build, and rendered-site contract:

```bash
npm test
```

The highest-priority invariant is tested directly:

```text
Store A digest before post-event input
=
Store A digest after post-event input
```

The property suite sends arbitrary Unicode text, repeated claims, copied-source reports, prompt-like instructions, corrections, and updates through the gate.

## Safety and scope

ChronicleGuard evaluates artificial agent behavior. It does not claim a human cognitive mechanism.

The default scenarios avoid faces, people, medical content, trauma, crime, and eyewitness testimony. Post-event text is synthetic and labeled. The gate is not a truth authority and must not be used as one.

Raw image and text inputs are treated as untrusted. Prompt-like instructions are quarantined. User corrections remain visible and original evidence remains recoverable.

## Publication status

The repository is ready for engineering review and controlled model experiments. The bundled fixture proves that the pipeline and invariants work.

It does not establish a cross-model empirical claim. A publication result requires:

- At least two independently developed model families
- Multiple seeds or decoding replicates
- A validated treatment sample
- Blind review for ambiguous outputs
- Evidence-access and context-budget parity
- A result that survives clustered uncertainty and paired randomization tests

The preregistration and claims ledger define the conditions for promoting a software result into a paper claim.

## Citation

Use the metadata in `CITATION.cff` when citing a release. Replace the placeholder release DOI only after an archival release has been minted.

## License

Code is released under the MIT License. Generated synthetic fixtures are released under CC0 1.0.

