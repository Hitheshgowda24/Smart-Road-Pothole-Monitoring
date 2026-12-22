"""Evaluate a persisted maintenance artifact against labelled CSV data."""

import argparse
import csv
import json
from pathlib import Path

from ai_service.maintenance import FEATURES


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        import joblib
        from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
    except ImportError as exc:
        parser.error(f"scikit-learn and joblib are required: {exc}")
    artifact = joblib.load(args.artifact)
    if tuple(artifact.get("features", ())) != FEATURES:
        parser.error("artifact feature contract mismatch")
    with args.data.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    x = [[float(row[name]) for name in FEATURES] for row in rows]
    y = [int(row["needs_maintenance"]) for row in rows]
    predicted = artifact["pipeline"].predict(x)
    precision, recall, f1, _ = precision_recall_fscore_support(y, predicted, average="binary", zero_division=0)
    result = {
        "provenance": "generated_evaluation",
        "data_provenance": sorted({row["provenance"] for row in rows}),
        "model_version": artifact["version"],
        "confusion_matrix": confusion_matrix(y, predicted, labels=[0, 1]).tolist(),
        "precision": float(precision), "recall": float(recall), "f1": float(f1), "rows": len(rows),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
