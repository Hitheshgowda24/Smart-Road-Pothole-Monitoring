"""Train Ultralytics detection weights on a validated RDD dataset."""

import argparse
from pathlib import Path

from ai_service.training.validate_rdd import validate_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="RDD YOLO dataset root")
    parser.add_argument("base_weights", help="Ultralytics base weights, e.g. yolov8n.pt")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--image-size", type=int, default=640)
    parser.add_argument("--project", type=Path, default=Path("runs/rdd"))
    args = parser.parse_args()
    errors = validate_dataset(args.dataset)
    if errors:
        parser.error("dataset validation failed: " + "; ".join(errors[:5]))
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        parser.error(f"Ultralytics is required: {exc}")
    yaml_path = args.dataset / "rdd.yaml"
    yaml_path.write_text(
        f"path: {args.dataset.resolve().as_posix()}\ntrain: images/train\nval: images/val\nnames:\n  0: D00\n  1: D10\n  2: D20\n  3: D40\n",
        encoding="utf-8",
    )
    model = YOLO(args.base_weights)
    model.train(data=str(yaml_path), epochs=args.epochs, imgsz=args.image_size, project=str(args.project))
    print("Training completed by Ultralytics; inspect the generated run directory for weights and metrics")


if __name__ == "__main__":
    main()
