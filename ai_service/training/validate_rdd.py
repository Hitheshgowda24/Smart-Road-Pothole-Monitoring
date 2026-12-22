"""Validate an RDD YOLO dataset structure and labels."""

import argparse
from pathlib import Path

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def validate_dataset(root: Path) -> list[str]:
    errors: list[str] = []
    for split in ("train", "val"):
        images = root / "images" / split
        labels = root / "labels" / split
        if not images.is_dir():
            errors.append(f"missing directory: images/{split}")
            continue
        if not labels.is_dir():
            errors.append(f"missing directory: labels/{split}")
            continue
        image_files = [p for p in images.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES]
        if not image_files:
            errors.append(f"no images in images/{split}")
        for image in image_files:
            label = labels / f"{image.stem}.txt"
            if not label.is_file():
                errors.append(f"missing label for {split}/{image.name}")
                continue
            for line_number, line in enumerate(label.read_text(encoding="utf-8").splitlines(), 1):
                parts = line.split()
                try:
                    values = [float(value) for value in parts]
                except ValueError:
                    errors.append(f"non-numeric label {label}:{line_number}")
                    continue
                if len(values) != 5 or int(values[0]) not in range(4) or any(not 0 <= v <= 1 for v in values[1:]):
                    errors.append(f"invalid YOLO label {label}:{line_number}")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    args = parser.parse_args()
    errors = validate_dataset(args.dataset)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        raise SystemExit(1)
    print("RDD dataset structure and labels are valid")


if __name__ == "__main__":
    main()
