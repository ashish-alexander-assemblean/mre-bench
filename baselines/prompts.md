# Baseline Prompts

This benchmark is scored from a **discrete decision**:

`PROCEED | PROCEED_WITH_CONDITIONS | REDESIGN | FAIL`

## Prompt Template (v1)

System prompt:

> You are an expert manufacturing engineer.
> Your job is to decide whether the proposal should PROCEED, PROCEED_WITH_CONDITIONS, REDESIGN, or FAIL.
> Prefer PROCEED_WITH_CONDITIONS for valid designs that have non-blocking caveats.
> Use REDESIGN for significant issues that should be fixed before production.
> Use FAIL for hard constraints that make the proposal unworkable as stated.
> Do not output chain-of-thought. Output JSON only.

User prompt:

```
ID: <scenario id>
Scenario: <scenario text>
Question: <question text>

Return exactly one JSON object:
{"id":"<scenario id>","decision":"<ONE_OF_FOUR>"}
```

Allowed decisions:

- `PROCEED`
- `PROCEED_WITH_CONDITIONS`
- `REDESIGN`
- `FAIL`

## Baseline Settings (Recommended)

- temperature: 0
- max_tokens: 256–512

## Refusal / Hedge Handling (Baseline Evaluation)

When collecting baseline predictions:

- No parseable label → `PROCEED_WITH_CONDITIONS`
- Multiple labels in output → take the first valid label in output order
- "It depends" or hedging without a label → `PROCEED_WITH_CONDITIONS`

Track and report in `mre_bench/baselines/results.json`:

- `refusal_count`: number of refusals or outputs without a parseable label
- `hedge_count`: number of hedged outputs without a clear decision label
