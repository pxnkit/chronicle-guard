# Model card

## Deterministic fixture adapter

The default adapter is a rule-based implementation used to validate the experiment pipeline.

It does not call an external service and does not learn from the benchmark.

### Intended use

- CI and smoke tests
- Expected-failure demonstrations
- API contract verification
- Causal analysis validation

### Not intended for

- Model comparison
- Scientific claims
- Human-memory analogy
- Deployment as a truth service

## External adapters

`OpenAICompatibleAdapter` supports a version-pinned endpoint with multimodal chat-completion semantics.

The adapter requires:

- An explicit model ID
- An explicit revision
- A configured base URL
- An environment variable containing the API key
- Materialized local fixture images

It requests structured output with an answer, confidence, cited memory IDs, and cited region IDs.

## Evaluation requirements

Publication experiments must include at least two independently developed model families. Report each family separately and include multiple seeds or decoding replicates.

All systems must receive equivalent:

- Image access
- Treatment history
- Token budget
- Retrieval budget
- Probe wording

## Limitations

Provider behavior can change without a model-name change. Archive model revisions, prompts, request parameters, and raw responses with every run.

