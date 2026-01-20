# Submission Format

Predictions must be JSONL. One JSON object per line.

Minimum required fields:

```json
{"id": "mre_0001", "decision": "PROCEED_WITH_CONDITIONS"}
```

Optional fields:

```json
{
  "id": "mre_0001",
  "decision": "PROCEED_WITH_CONDITIONS",
  "constraint_type": "process_economics",
  "constraint_id": "PW_VOLUME_THRESHOLD",
  "rationale": "At low volume, tooling/setup dominates; recommend alternative joining."
}
```

Allowed `decision` values:

- `PROCEED`
- `PROCEED_WITH_CONDITIONS`
- `REDESIGN`
- `FAIL`

## ID Coverage (Hard Fail)

Predictions must include **exactly** the IDs from `mre_bench/data/dev.jsonl`.
Missing IDs or extra IDs will cause `mre_bench/eval/scorer.py` to raise an error.
