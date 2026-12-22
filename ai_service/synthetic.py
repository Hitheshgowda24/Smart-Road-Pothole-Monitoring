"""Transparent synthetic maintenance data for software demonstrations only."""

import argparse
import csv
import random
from pathlib import Path

DISCLAIMER = "synthetic_demo_only_not_real_validation"


def generate(rows: int, seed: int = 42) -> list[dict[str, int | float | str]]:
    rng = random.Random(seed)
    result = []
    for index in range(rows):
        mean = rng.random()
        maximum = min(1.0, mean + rng.random() * (1.0 - mean))
        detections = rng.randint(0, 24)
        repeats = rng.randint(0, 12)
        days = rng.randint(0, 900)
        latent = mean * 0.25 + maximum * 0.30 + min(detections / 20, 1) * 0.2 + min(repeats / 10, 1) * 0.15 + min(days / 730, 1) * 0.1
        result.append({
            "segment_group": f"synthetic_segment_{index % max(2, rows // 10)}",
            "mean_fused_score": round(mean, 6),
            "max_fused_score": round(maximum, 6),
            "detection_count_30d": detections,
            "repeat_count": repeats,
            "days_since_maintenance": days,
            "needs_maintenance": int(latent >= 0.5),
            "provenance": DISCLAIMER,
        })
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    records = generate(args.rows, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    print(f"Wrote {len(records)} rows; provenance={DISCLAIMER}")


if __name__ == "__main__":
    main()
