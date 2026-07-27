# Reproducibility checklist

## Code

- [ ] Tagged release
- [ ] Clean checkout reproduces the fixture
- [ ] Python and Node lockfiles present
- [ ] CI green on the release commit
- [ ] API schema archived

## Data

- [ ] Dataset manifest archived
- [ ] Image digests verified
- [ ] Base-scene split check passes
- [ ] Treatment sample independently reviewed
- [ ] License and redistribution status reviewed

## Models

- [ ] Model IDs recorded
- [ ] Revisions recorded
- [ ] Prompts recorded
- [ ] Decoding parameters recorded
- [ ] Image preprocessing recorded
- [ ] Retry policy recorded

## Analysis

- [ ] Raw responses archived
- [ ] Paired estimator reproduced
- [ ] Cluster bootstrap reproduced
- [ ] Randomization inference reproduced
- [ ] Per-model null results retained
- [ ] Judge sensitivity reported

## Claims

- [ ] Every abstract number maps to a run artifact
- [ ] Every table has a generation script
- [ ] Every figure has a generation script
- [ ] Fixture metrics are labeled as software checks
- [ ] Limitations include failed or null hypotheses

