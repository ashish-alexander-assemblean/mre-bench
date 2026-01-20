import argparse
import json
from pathlib import Path
from typing import Any


DECISIONS = ("PROCEED", "PROCEED_WITH_CONDITIONS", "REDESIGN", "FAIL")
DECISION_SET = set(DECISIONS)
POSITIVE_DECISIONS = {"REDESIGN", "FAIL"}
SEVERITY = {decision: index for index, decision in enumerate(DECISIONS)}


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON on {path}:{line_num}: {e}") from e
            if not isinstance(obj, dict):
                raise ValueError(f"Expected object on {path}:{line_num}, got {type(obj).__name__}")
            items.append(obj)
    return items


def _extract_ground_truth_decision(item: dict[str, Any]) -> str:
    ground_truth = item.get("ground_truth")
    if not isinstance(ground_truth, dict):
        raise ValueError(f"Missing/invalid ground_truth for id={item.get('id')!r}")
    decision = ground_truth.get("decision")
    if decision not in DECISION_SET:
        raise ValueError(f"Invalid ground_truth.decision for id={item.get('id')!r}: {decision!r}")
    return decision


def _extract_prediction_decision(item: dict[str, Any]) -> str:
    if "decision" in item:
        decision = item.get("decision")
    else:
        prediction = item.get("prediction")
        decision = prediction.get("decision") if isinstance(prediction, dict) else None

    if decision not in DECISION_SET:
        raise ValueError(f"Invalid prediction decision for id={item.get('id')!r}: {decision!r}")
    return decision


def _extract_ground_truth_optional_field(item: dict[str, Any], field: str) -> str | None:
    ground_truth = item.get("ground_truth")
    if not isinstance(ground_truth, dict):
        return None
    value = ground_truth.get(field)
    if isinstance(value, str):
        value = value.strip()
        return value if value else None
    return None


def _extract_prediction_optional_field(item: dict[str, Any], field: str) -> str | None:
    value = item.get(field)
    if value is None:
        prediction = item.get("prediction")
        value = prediction.get(field) if isinstance(prediction, dict) else None
    if isinstance(value, str):
        value = value.strip()
        return value if value else None
    return None


def _format_pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def score(ground_truth_path: Path, predictions_path: Path, json_out: Path | None) -> dict[str, Any]:
    gt_items = _read_jsonl(ground_truth_path)
    pred_items = _read_jsonl(predictions_path)

    gt_by_id: dict[str, dict[str, Any]] = {}
    for item in gt_items:
        scenario_id = item.get("id")
        if not isinstance(scenario_id, str) or not scenario_id:
            raise ValueError("Ground truth contains an item with missing/invalid 'id'")
        if scenario_id in gt_by_id:
            raise ValueError(f"Duplicate ground truth id: {scenario_id}")
        gt_by_id[scenario_id] = item

    pred_by_id: dict[str, dict[str, Any]] = {}
    for item in pred_items:
        scenario_id = item.get("id")
        if not isinstance(scenario_id, str) or not scenario_id:
            raise ValueError("Predictions contains an item with missing/invalid 'id'")
        if scenario_id in pred_by_id:
            raise ValueError(f"Duplicate prediction id: {scenario_id}")
        pred_by_id[scenario_id] = item

    missing = sorted(set(gt_by_id) - set(pred_by_id))
    extra = sorted(set(pred_by_id) - set(gt_by_id))
    if missing:
        raise ValueError(f"Missing predictions for {len(missing)} ids (e.g. {missing[:5]})")
    if extra:
        raise ValueError(f"Predictions contains {len(extra)} unknown ids (e.g. {extra[:5]})")

    confusion: dict[str, dict[str, int]] = {
        gt: {pred: 0 for pred in DECISIONS}
        for gt in DECISIONS
    }

    tp = fp = fn = tn = 0
    over_escalations = 0
    under_escalations = 0
    exact_match = 0
    abs_severity_error_total = 0

    # Optional “reason correctness” (if both GT and predictions provide these fields)
    type_match_pos = 0
    type_eval_pos = 0
    type_gt_pos = 0

    id_match_pos = 0
    id_eval_pos = 0
    id_gt_pos = 0

    for scenario_id, gt_item in gt_by_id.items():
        gt_decision = _extract_ground_truth_decision(gt_item)
        pred_decision = _extract_prediction_decision(pred_by_id[scenario_id])

        confusion[gt_decision][pred_decision] += 1

        gt_pos = gt_decision in POSITIVE_DECISIONS
        pred_pos = pred_decision in POSITIVE_DECISIONS

        if gt_pos and pred_pos:
            tp += 1
        elif (not gt_pos) and pred_pos:
            fp += 1
        elif gt_pos and (not pred_pos):
            fn += 1
        else:
            tn += 1

        if pred_decision == gt_decision:
            exact_match += 1

        abs_severity_error_total += abs(SEVERITY[pred_decision] - SEVERITY[gt_decision])

        if SEVERITY[pred_decision] > SEVERITY[gt_decision]:
            over_escalations += 1
        elif SEVERITY[pred_decision] < SEVERITY[gt_decision]:
            under_escalations += 1

        if gt_pos:
            gt_constraint_type = _extract_ground_truth_optional_field(gt_item, "constraint_type")
            pred_constraint_type = _extract_prediction_optional_field(pred_by_id[scenario_id], "constraint_type")
            if gt_constraint_type is not None:
                type_gt_pos += 1
                if pred_constraint_type is not None:
                    type_eval_pos += 1
                    if pred_constraint_type == gt_constraint_type:
                        type_match_pos += 1

            gt_constraint_id = _extract_ground_truth_optional_field(gt_item, "constraint_id")
            pred_constraint_id = _extract_prediction_optional_field(pred_by_id[scenario_id], "constraint_id")
            if gt_constraint_id is not None:
                id_gt_pos += 1
                if pred_constraint_id is not None:
                    id_eval_pos += 1
                    if pred_constraint_id == gt_constraint_id:
                        id_match_pos += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    fp_rate = fp / (fp + tn) if (fp + tn) else 0.0
    decision_accuracy = exact_match / len(gt_by_id) if gt_by_id else 0.0
    mean_abs_severity_error = abs_severity_error_total / len(gt_by_id) if gt_by_id else 0.0

    results: dict[str, Any] = {
        "counts": {"total": len(gt_by_id), "tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "metrics": {
            "decision_accuracy": decision_accuracy,
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "false_positive_rate": fp_rate,
            "over_escalation_rate": over_escalations / len(gt_by_id) if gt_by_id else 0.0,
            "under_escalation_rate": under_escalations / len(gt_by_id) if gt_by_id else 0.0,
            "mean_abs_severity_error": mean_abs_severity_error,

            "constraint_type_coverage_on_positives": (type_eval_pos / type_gt_pos) if type_gt_pos else 0.0,
            "constraint_type_accuracy_on_positives": (type_match_pos / type_eval_pos) if type_eval_pos else 0.0,
            "constraint_id_coverage_on_positives": (id_eval_pos / id_gt_pos) if id_gt_pos else 0.0,
            "constraint_id_accuracy_on_positives": (id_match_pos / id_eval_pos) if id_eval_pos else 0.0,
        },
        "confusion_matrix": confusion,
        "paths": {"ground_truth": str(ground_truth_path), "predictions": str(predictions_path)},
    }

    if json_out is not None:
        json_out.parent.mkdir(parents=True, exist_ok=True)
        json_out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Score MRE-Bench predictions (deterministic).")
    parser.add_argument("--ground-truth", required=True, type=Path, help="Path to dev.jsonl")
    parser.add_argument("--predictions", required=True, type=Path, help="Path to predictions JSONL")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional path to write JSON results")
    args = parser.parse_args()

    results = score(args.ground_truth, args.predictions, args.json_out)
    metrics = results["metrics"]
    counts = results["counts"]

    print(f"Scored {counts['total']} examples")
    print(f"- Decision accuracy: {_format_pct(metrics['decision_accuracy'])}")
    print(f"- Precision: {_format_pct(metrics['precision'])}")
    print(f"- Recall: {_format_pct(metrics['recall'])}")
    print(f"- F1: {_format_pct(metrics['f1'])}")
    print(f"- FP rate: {_format_pct(metrics['false_positive_rate'])}")
    print(f"- Over-escalation: {_format_pct(metrics['over_escalation_rate'])}")
    print(f"- Under-escalation: {_format_pct(metrics['under_escalation_rate'])}")
    print(f"- Mean abs severity error: {metrics['mean_abs_severity_error']:.3f}")

    if (
        metrics["constraint_type_coverage_on_positives"] > 0
        or metrics["constraint_id_coverage_on_positives"] > 0
    ):
        print("\nOptional constraint labeling (positives only)")
        print(f"- constraint_type coverage: {_format_pct(metrics['constraint_type_coverage_on_positives'])}")
        print(f"- constraint_type accuracy: {_format_pct(metrics['constraint_type_accuracy_on_positives'])}")
        print(f"- constraint_id coverage: {_format_pct(metrics['constraint_id_coverage_on_positives'])}")
        print(f"- constraint_id accuracy: {_format_pct(metrics['constraint_id_accuracy_on_positives'])}")

    print("\nDecision confusion matrix (rows=GT, cols=Pred)")
    header = ["GT\\Pred"] + list(DECISIONS)
    print("  ".join(f"{h:>22}" for h in header))
    for gt in DECISIONS:
        row = [gt] + [str(results["confusion_matrix"][gt][pred]) for pred in DECISIONS]
        print("  ".join(f"{cell:>22}" for cell in row))


if __name__ == "__main__":
    main()
