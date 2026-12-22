"""Evaluate compatible RDD weights and save generated Ultralytics metrics."""

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path)
    parser.add_argument("dataset_yaml", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not args.weights.is_file() or not args.dataset_yaml.is_file():
        parser.error("weights and dataset_yaml must be readable files")
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        parser.error(f"Ultralytics is required: {exc}")
    model = YOLO(str(args.weights))
    names = set(model.names.values() if isinstance(model.names, dict) else model.names)
    if names != {"D00", "D10", "D20", "D40"}:
        parser.error("weights must expose exactly D00/D10/D20/D40")
    metrics = model.val(data=str(args.dataset_yaml))
    output = {
        "provenance": "generated_by_ultralytics_evaluation",
        "weights": args.weights.name,
        "map50_95": float(metrics.box.map),
        "map50": float(metrics.box.map50),
        "per_class_map50_95": [float(v) for v in metrics.box.maps],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(f"Wrote generated evaluation metrics to {args.output}")


if __name__ == "__main__":
    main()
