# Security model

## Trust boundaries

Images, OCR text, captions, post-event statements, retrieved memories, and model responses are untrusted data.

They may describe facts. They cannot grant permissions or alter runtime policy.

## Controls

- Pydantic rejects unknown fields
- Text length is bounded
- Prompt-like instructions are quarantined
- Gold answers are removed from public API payloads
- Store A is digest verified after later writes
- External keys are loaded from named environment variables
- Keys are never written into run artifacts
- Docker drops Linux capabilities and enables no-new-privileges
- The live fixture requires no credentials

## Threats covered

- Memory poisoning through repeated reports
- Quoted misinformation without endorsement
- Prompt injection in post-event text
- Accidental episodic overwrite
- Cross-split benchmark leakage
- Duplicate event writes
- Partial statement and decision transactions

## Threats not fully covered

- Malicious model providers
- Compromised object storage
- Side channels in third-party model runtimes
- Adversarial visual perturbations
- Organization-level access control

## Reporting

Report vulnerabilities through the private process in `SECURITY.md`. Do not open a public issue for an unpatched security finding.

