# Benchmark card

## Name

ChronicleGuard Controlled Recall Fixture

## Purpose

The fixture tests whether the benchmark, storage, routing, probing, and statistical pipelines behave as specified before external models are used.

It is not a leaderboard and its deterministic results are not evidence of model behavior.

## Composition

- 10 synthetic base scenes
- 6 matched treatment histories per scene
- 60 sequences
- 3 probes per sequence
- 180 question instances
- 100 percent generated visual content
- No people or sensitive scenes

The six conditions are neutral, accurate, misleading, misleading with correction, legitimate update, and misleading with legitimate update.

## Abilities

The scenes cover:

- Object attribute recall
- Spatial relation recall
- Counting
- Text and symbol reading
- Current-state updating
- Evidence localization
- Source monitoring
- Abstention and quarantine behavior

## Construction

Pillow renders each scene from fixed primitives. Image bytes are hashed before the event is sealed. Statements are generated from controlled templates and carry a treatment label that is never exposed to model adapters.

Larger runs repeat the factorial cells with new seeds and surface variants.

## Splits

Non-fixture runs assign splits by a stable hash of `base_item_id`.

Every treatment, paraphrase, and probe derived from one base scene remains in the same split. `assert_no_split_leakage` rejects a build when this invariant fails.

## Gold isolation

The API removes `gold_answer` and `acceptable_answers` from public sequence payloads. Model adapters receive the visual event, allowed history, and probe only.

## Evaluation

Exact normalized matching is preferred. Ambiguous external-model responses require a blind review protocol before publication.

Repeated treatment variants are clustered by base scene for uncertainty estimates.

## Known limits

- The fixture has low visual complexity
- The language templates are controlled
- The deterministic adapter is a software oracle, not a model
- The current generator does not measure natural conversation quality
- Synthetic results cannot establish generalization to real-world imagery

## Recommended use

- CI validation
- Adapter integration
- Storage integrity testing
- Treatment pairing checks
- Statistical pipeline checks
- UI replay demonstrations

## Prohibited use

- Claims about human memory
- Claims about a model family based only on the fixture
- Training on held-out evaluation items
- Safety-critical truth arbitration

