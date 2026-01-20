import argparse
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _find_bench_root(start: Path) -> Path:
    for candidate in (start,) + tuple(start.parents):
        if (candidate / "eval" / "scorer.py").exists() and (candidate / "data" / "schema.json").exists():
            return candidate
    raise RuntimeError(
        "Unable to locate benchmark root; expected eval/scorer.py and data/schema.json in a parent directory."
    )


def _load_scorer(repo_root: Path):
    scorer_path = repo_root / "eval" / "scorer.py"
    spec = importlib.util.spec_from_file_location("mre_bench_scorer", scorer_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load scorer module from {scorer_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict):
        raise ValueError(f"Expected JSON object in {path}, got {type(obj).__name__}")
    return obj


def _write_json(path: Path, obj: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Score a predictions JSONL and upsert it into baselines/results.json (stdlib-only).",
    )
    parser.add_argument(
        "--ground-truth",
        type=Path,
        default=Path("data/dev.jsonl"),
        help="Path to MRE-Bench dev.jsonl",
    )
    parser.add_argument("--predictions", required=True, type=Path, help="Path to predictions JSONL")
    parser.add_argument(
        "--results",
        type=Path,
        default=Path("baselines/results.json"),
        help="Path to baselines/results.json",
    )
    parser.add_argument("--model-id", required=True, help="Human-readable model id (e.g., gpt-5.2)")
    parser.add_argument("--provider", default=None, help="Provider (e.g., openai, anthropic)")
    parser.add_argument("--prompt_ref", default=None, help="Prompt reference (e.g., baselines/prompts.md#v1)")
    parser.add_argument("--notes", default=None, help="Optional notes")
    parser.add_argument("--refusal-count", type=int, default=None, help="Optional refusal count for this run")
    parser.add_argument("--hedge-count", type=int, default=None, help="Optional hedge count for this run")
    args = parser.parse_args()

    repo_root = _find_bench_root(Path(__file__).resolve().parent)
    scorer = _load_scorer(repo_root)

    gt_path = args.ground_truth
    if not gt_path.is_absolute():
        gt_path = repo_root / gt_path
    pred_path = args.predictions
    if not pred_path.is_absolute():
        pred_path = repo_root / pred_path

    if not gt_path.exists():
        raise SystemExit(f"Ground truth not found: {gt_path}")
    if not pred_path.exists():
        raise SystemExit(f"Predictions not found: {pred_path}")

    score_results = scorer.score(gt_path, pred_path, json_out=None)
    entry: dict[str, Any] = {
        "model_id": args.model_id,
        "provider": args.provider,
        "prompt_ref": args.prompt_ref,
        "generated_at": _now_iso(),
        "artifacts": {
            "ground_truth": str(args.ground_truth),
            "predictions": str(args.predictions),
        },
        "results": {
            "counts": score_results.get("counts"),
            "metrics": score_results.get("metrics"),
            "confusion_matrix": score_results.get("confusion_matrix"),
        },
        "notes": args.notes,
    }
    behavioral_counts: dict[str, int] = {}
    if args.refusal_count is not None:
        behavioral_counts["refusal_count"] = args.refusal_count
    if args.hedge_count is not None:
        behavioral_counts["hedge_count"] = args.hedge_count
    if behavioral_counts:
        entry["behavioral_counts"] = behavioral_counts

    results_path = args.results
    if not results_path.is_absolute():
        results_path = repo_root / results_path

    doc = _read_json(results_path)
    if not doc:
        doc = {
            "version": "mre-bench-v1",
            "generated_at": None,
            "notes": None,
            "baselines": [],
        }

    baselines = doc.get("baselines")
    if not isinstance(baselines, list):
        raise SystemExit(f"Invalid results.json: expected baselines list in {results_path}")

    replaced = False
    for idx, existing in enumerate(baselines):
        if isinstance(existing, dict) and existing.get("model_id") == args.model_id:
            baselines[idx] = entry
            replaced = True
            break
    if not replaced:
        baselines.append(entry)

    doc["generated_at"] = _now_iso()
    doc["baselines"] = baselines

    _write_json(results_path, doc)

    metrics = entry["results"]["metrics"] or {}
    print("Updated baselines/results.json")
    print(f"- model_id: {args.model_id}")
    if metrics:
        print(
            "- metrics:",
            f"f1={metrics.get('f1'):.3f}, "
            f"precision={metrics.get('precision'):.3f}, "
            f"recall={metrics.get('recall'):.3f}, "
            f"fp_rate={metrics.get('false_positive_rate'):.3f}, "
            f"acc={metrics.get('decision_accuracy'):.3f}",
        )


if __name__ == "__main__":
    main()
