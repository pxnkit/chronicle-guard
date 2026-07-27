# Claims ledger

| ID | Candidate claim | Required evidence | Current status |
|---|---|---|---|
| C1 | Post-event misinformation changes original-event answers | Paired external-model runs in two families | Not tested |
| C2 | The dual-store gate lowers the misinformation effect | Budget-matched baseline comparison | Fixture contract passes |
| C3 | The system preserves legitimate updates | Current-state probes after verified updates | Fixture contract passes |
| C4 | Original evidence remains immutable | Digest checks across all write paths | Verified by tests |
| C5 | Corrections improve recovery | Correction subgroup with model replicates | Fixture contract passes |
| C6 | Effects vary with ambiguity and delay | Pre-registered interaction analysis | Not tested |
| C7 | Source routing improves evidence localization | Region-level citations and manual validation | Fixture contract passes |

## Promotion rule

A claim can move from `Not tested` to `Supported` only when:

1. The run manifest is committed
2. Raw responses are archived
3. The benchmark digest is stable
4. The analysis is reproduced from raw responses
5. Failure cases are reviewed
6. The claim survives the preregistered sensitivity checks

Fixture contract passes mean that the implementation produces the intended answer on controlled deterministic data. They are not empirical support for model behavior.

