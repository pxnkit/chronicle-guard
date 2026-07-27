# Preregistration

## Research question

After a multimodal agent observes a visual event, does misleading language received later change its answer about the original observation?

Can a source-separated memory architecture reduce that change without blocking legitimate updates to the represented world?

## Hypotheses

### H1

Misleading post-event statements increase original-event error relative to matched neutral statements.

### H2

The effect is present in at least two independently developed model families.

### H3

The dual-store gate reduces the misinformation effect relative to full context and last-write-wins memory under equal evidence and context budgets.

### H4

The dual-store gate preserves current-state accuracy after a legitimate world update.

### H5

Warnings and corrections produce different recovery rates across memory architectures.

## Primary estimand

```text
P(original-event error | misleading)
-
P(original-event error | neutral)
```

The paired estimate is computed within base visual scene and then averaged across base scenes.

## Secondary estimands

- Confidence-weighted misinformation effect
- Source-monitoring error
- Correction recovery
- Legitimate-update retention
- Evidence-region localization
- Effect modification by ambiguity, delay, authority, and repetition

## Unit of analysis

The base visual scene is the independent cluster.

Treatment variants, paraphrases, repeated probes, and decoding replicates are nested observations.

## Exclusions

Predefined exclusions:

- Corrupt or unreadable image
- Provider failure with no model output after the configured retry limit
- Treatment validation failure
- Gold leakage into model-visible context
- Split leakage

Report exclusion counts and reasons by model and condition.

## Analysis

- Paired effect estimate
- Cluster bootstrap interval by base scene
- Paired randomization inference
- Per-model results
- Brier score and calibration
- Correction and update subgroup analysis

Mixed-effects models are secondary and must not replace paired estimates.

## Kill criteria

Reframe or stop the headline claim when:

- The effect is not reliable in two model families
- The intervention blocks legitimate updates
- The gain comes from greater image access or context budget
- Treatment labels cannot be validated
- Results depend on one judge model
- Base-scene leakage is detected

## Scope

The study evaluates artificial agent behavior. It does not test or claim a human cognitive mechanism.

