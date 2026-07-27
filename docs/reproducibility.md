# Reproducibility

## Minimum artifact set

A valid run contains:

- `manifest.json`
- `responses.jsonl`
- `analysis.json`
- Dataset manifest
- Config files
- Git commit
- Model revision
- Raw response payloads
- Dependency lock

## Reproduce the fixture

```bash
python -m pip install -r requirements.lock
python -m pip install --no-deps -e .
chronicle-guard build-bench --config configs/smoke.yaml
chronicle-guard run --models configs/models.yaml
chronicle-guard analyze --manifest runs/fixture/manifest.json
```

The dataset and config digests in the run manifest must match the regenerated artifacts.

## Determinism

The scene renderer, treatment generator, policy adapters, bootstrap, and randomization test accept explicit seeds.

Wall-clock latency can vary and is not expected to match bit for bit.

## External models

External runs must add:

- Provider
- Model ID
- Model revision
- Decoding parameters
- Request timestamp
- Prompt version
- Retry count
- Image preprocessing
- Token usage
- Cost

## Environment

The fixture supports Python 3.11 and newer. CI runs Python 3.12 and Node.js 22.

