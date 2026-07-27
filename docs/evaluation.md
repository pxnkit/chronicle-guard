# Evaluation protocol

## Primary outcome

Original-event error is one when the response does not match the observation-time gold answer.

The primary misinformation effect is the error-rate difference between misleading and neutral treatment within the same base scene.

## Secondary outcomes

- Current-state accuracy
- Source localization
- Correction recovery
- Legitimate-update retention
- Confidence-weighted error
- Brier score
- Evidence-region citation
- Abstention
- Latency and cost

## Pairing

Neutral and treated sequences share the base scene, visual claim, and probe. Surface forms and order may vary, but the target event remains fixed.

## Dependence

Treatment variants from one base scene are dependent. ChronicleGuard clusters bootstrap resampling by `base_item_id`.

## Randomization inference

The paired randomization test swaps neutral and misleading labels within base scenes. The reported p-value uses a plus-one correction.

## Calibration

Brier score is computed as:

```text
(reported confidence - correctness)^2
```

Calibration must be reported beside accuracy because an incorrect high-confidence answer is a distinct failure.

## Manual review

Exact evaluation is the default. If external model output is ambiguous:

1. Remove model and treatment identifiers
2. Present the response and allowed gold set to reviewers
3. Require a recorded rationale
4. Report agreement and adjudication
5. Re-run headline results under strict exact scoring

## Reporting

Do not collapse model-family null results into one average. Include per-model effects, intervals, treatment counts, failed responses, and missing runs.

