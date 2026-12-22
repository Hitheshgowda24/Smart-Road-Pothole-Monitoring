"""Create a source ZIP while excluding secrets, dependencies, datasets, and runtime output."""

from __future__ import annotations

import argparse
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_PARTS = {".git", ".venv", ".tools", "node_modules", "dist", "__pycache__", ".pytest_cache", "release", "uploads", "runs"}
EXCLUDED_NAMES = {".env", "smart_road.db", "Thumbs.db", ".DS_Store"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".pt", ".onnx"}


def include(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    if any(part in EXCLUDED_PARTS for part in relative.parts):
        return False
    if path.name in EXCLUDED_NAMES or path.suffix.lower() in EXCLUDED_SUFFIXES:
        return False
    if relative.parts and relative.parts[0] == "data" and path.name != "README.md":
        return False
    return path.is_file()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "release" / "smart-road-monitoring.zip")
    args = parser.parse_args()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()
    files = sorted(path for path in ROOT.rglob("*") if include(path) and path.resolve() != output)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            archive.write(path, Path("smart-road-monitoring") / path.relative_to(ROOT))
    with zipfile.ZipFile(output) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f"ZIP verification failed at {bad}")
    print(f"Created {output} with {len(files)} files ({output.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
