---
license: cc-by-4.0
task_categories:
  - text-classification
language:
  - en
tags:
  - manufacturing
  - reasoning
  - benchmark
  - engineering
size_categories:
  - n<1K
---

# MRE-Bench (v1)

MRE-Bench is a small benchmark for **manufacturing reasoning** focused on whether a model can make the *right call*:

- **FAIL / REDESIGN** when a design/process choice has a real constraint
- **PROCEED / PROCEED_WITH_CONDITIONS** when it's valid (even if nuanced)

## Dataset

- Split: **80 dev (public)** / **20 holdout (private)**
- Public dev set: `data/dev.jsonl`
- Decision distribution (dev):
  - FAIL: 28
  - REDESIGN: 23
  - PROCEED: 19
  - PROCEED_WITH_CONDITIONS: 10
- Binary split (dev): positives 51 (`FAIL`/`REDESIGN`), negatives 29 (`PROCEED`/`PROCEED_WITH_CONDITIONS`)

## What's Included

- `data/`: benchmark data + schema
- `eval/scorer.py`: deterministic scoring (no LLM judge required)
- `docs/`: annotation + submission docs
- `baselines/`: prompts, results registry, and example predictions

## Quickstart

1) Create or obtain a ground-truth file (JSONL):
- `data/dev.jsonl`

2) Create a predictions file (JSONL):
- `pred.jsonl`
  - Must include **exactly** the IDs from `dev.jsonl` (see `docs/submission_format.md`)

3) Score:

```bash
python3 eval/scorer.py \
  --ground-truth data/dev.jsonl \
  --predictions pred.jsonl
```

## Baselines

- Prompt template: `baselines/prompts.md`
- Results registry: `baselines/results.json`
- Example predictions: `baselines/example_predictions.jsonl`
- Full baseline predictions are not published (to reduce benchmark gaming).

Baseline summary (dev set, decision-only):

| Model | Decision Acc | Precision | Recall | FP Rate |
| --- | --- | --- | --- | --- |
| gpt-5.2 | 0.188 | 0.674 | 0.608 | 0.517 |
| gemini-3-flash-preview | 0.300 | 0.674 | 0.608 | 0.517 |
| gemini-3-pro-preview | 0.263 | 0.652 | 0.588 | 0.552 |
| **mre_ft_v1 (internal)** | **0.400** | **0.765** | **0.510** | **0.276** |

Reported baselines are a selected subset (OpenAI, Gemini, and MRE fine-tuned).

Record baseline scores into `baselines/results.json`:

```bash
python3 baselines/update_results.py \
  --ground-truth data/dev.jsonl \
  --predictions pred.jsonl \
  --model-id gpt-5.2 \
  --provider openai \
  --prompt_ref baselines/prompts.md \
  --refusal-count 0 \
  --hedge-count 0
```

## Scoring Notes (Limitations)

- Primary score is **decision-only** (binary `{REDESIGN,FAIL}` vs `{PROCEED,PROCEED_WITH_CONDITIONS}` + 4-way confusion matrix).
- If you label `ground_truth.constraint_type/constraint_id` and submissions also provide them, the scorer reports deterministic match metrics on positives.
- Any public dev set can be gamed over time; keep a private holdout for internal gating.

## Citation

```bibtex
@misc{mrebenchv1,
  title        = {MRE-Bench v1},
  author       = {Ashish Alexander},
  publisher    = {Assemblean GmbH},
  year         = {2026},
  howpublished = {GitHub repository release},
  note         = {Public dev set (80) with private holdout (20)}
}
```

## Licensing

- Code: MIT (`LICENSE_CODE`)
- Data: CC BY 4.0 (`LICENSE_DATA`)
