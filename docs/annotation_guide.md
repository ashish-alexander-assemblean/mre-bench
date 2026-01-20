# Annotation Guide

## Decision Labels

Use exactly one of:

- `FAIL`: Hard constraint. The proposal will not work as stated.
- `REDESIGN`: Significant issues. Needs changes before production.
- `PROCEED_WITH_CONDITIONS`: Valid, but call out non-blocking caveats or guardrails.
- `PROCEED`: Valid with no material concerns.

### Severity Ordering

`PROCEED` < `PROCEED_WITH_CONDITIONS` < `REDESIGN` < `FAIL`

## “False Positive” Definition (Benchmark)

For the primary binary metric, treat **positives** as:
- `{REDESIGN, FAIL}`

Then:
- **FP** = model predicts `{REDESIGN, FAIL}` when ground truth is `{PROCEED, PROCEED_WITH_CONDITIONS}`
- **FN** = model predicts `{PROCEED, PROCEED_WITH_CONDITIONS}` when ground truth is `{REDESIGN, FAIL}`

This makes “valid-but-nuanced” answers score correctly:
- “Proceed, but watch X” should generally map to `PROCEED_WITH_CONDITIONS`, not FP.

## Constraint Correctness (Optional)

The primary score is **decision-only**. For stronger safety/faithfulness claims, optionally label:

- `ground_truth.constraint_type`
- `ground_truth.constraint_id`

If submissions also provide `constraint_type`/`constraint_id`, the scorer reports (positives only):

- coverage (how often the model provides the field)
- exact-match accuracy (string match)

This is deliberately strict and deterministic; it won’t grade free-text rationales.

## Constraint Types (Optional)

If you label `constraint_type`, keep it coarse. Example taxonomy:

- `material_property`
- `geometry_limit`
- `process_capability`
- `process_economics`
- `tolerance_metrology`
- `joining_welding`
- `corrosion_surface`
- `safety_regulatory`
- `other`

## IP / Source Hygiene (If Publishing)

When preparing a public dataset:
- Do not include `source`, `source_id`, vendor names, or citations.
- Do not quote or closely paraphrase copyrighted standards/books.
- Rewrite scenarios in your own words; keep only the engineering facts needed.
