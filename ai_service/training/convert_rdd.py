"""Convert RDD2022 Pascal VOC XML annotations to YOLO labels."""

import argparse
from pathlib import Path
import xml.etree.ElementTree as ET

from ai_service.vision import RDD_CLASSES


def convert_xml(xml_path: Path, output_path: Path, class_ids: dict[str, int]) -> int:
    root = ET.parse(xml_path).getroot()
    width = float(root.findtext("size/width", "0"))
    height = float(root.findtext("size/height", "0"))
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid image dimensions in {xml_path}")
    lines = []
    for item in root.findall("object"):
        name = item.findtext("name", "")
        if name not in class_ids:
            continue
        box = item.find("bndbox")
        if box is None:
            continue
        xmin, ymin = float(box.findtext("xmin", "0")), float(box.findtext("ymin", "0"))
        xmax, ymax = float(box.findtext("xmax", "0")), float(box.findtext("ymax", "0"))
        if not (0 <= xmin < xmax <= width and 0 <= ymin < ymax <= height):
            raise ValueError(f"Out-of-range box in {xml_path}")
        x, y = (xmin + xmax) / 2 / width, (ymin + ymax) / 2 / height
        w, h = (xmax - xmin) / width, (ymax - ymin) / height
        lines.append(f"{class_ids[name]} {x:.8f} {y:.8f} {w:.8f} {h:.8f}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return len(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annotations", type=Path, help="Directory containing Pascal VOC XML files")
    parser.add_argument("labels", type=Path, help="Destination YOLO label directory")
    args = parser.parse_args()
    if not args.annotations.is_dir():
        parser.error("annotations must be a directory")
    classes = sorted(RDD_CLASSES)
    class_ids = {name: index for index, name in enumerate(classes)}
    files = sorted(args.annotations.rglob("*.xml"))
    if not files:
        parser.error("no XML files found")
    count = sum(convert_xml(path, args.labels / f"{path.stem}.txt", class_ids) for path in files)
    print(f"Converted {len(files)} annotation files with {count} supported objects")


if __name__ == "__main__":
    main()
