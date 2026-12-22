"""Train and persist a versioned RandomForest maintenance model."""

import argparse
import csv
from datetime import UTC, datetime
import json
from pathlib import Path

from ai_service.maintenance import FEATURES, build_model_card


def _read(path: Path):
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    required = {*FEATURES, "segment_group", "needs_maintenance", "provenance"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"CSV requires columns: {sorted(required)}")
    x = [[float(row[name]) for name in FEATURES] for row in rows]
    y = [int(row["needs_maintenance"]) for row in rows]
    groups = [row["segment_group"] for row in rows]
    provenance = sorted({row["provenance"] for row in rows})
    return x, y, groups, provenance


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        import joblib
        import sklearn
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
        from sklearn.model_selection import GroupShuffleSplit
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler
    except ImportError as exc:
        parser.error(f"scikit-learn and joblib are required: {exc}")
    try:
        x, y, groups, provenance = _read(args.data)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=args.seed)
    train_idx, test_idx = next(splitter.split(x, y, groups))
    x_train, y_train = [x[i] for i in train_idx], [y[i] for i in train_idx]
    x_test, y_test = [x[i] for i in test_idx], [y[i] for i in test_idx]
    if len(set(y_train)) < 2:
        parser.error("grouped training split must contain both target classes")
    pipeline = Pipeline([
        ("scale", StandardScaler()),
        ("forest", RandomForestClassifier(n_estimators=200, random_state=args.seed, class_weight="balanced")),
    ])
    pipeline.fit(x_train, y_train)
    predictions = pipeline.predict(x_test)
    precision, recall, f1, _ = precision_recall_fscore_support(y_test, predictions, average="binary", zero_division=0)
    metrics = {
        "confusion_matrix": confusion_matrix(y_test, predictions, labels=[0, 1]).tolist(),
        "precision": float(precision), "recall": float(recall), "f1": float(f1),
        "test_rows": len(test_idx), "split": "grouped_by_segment_group",
    }
    version = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    artifact = {"pipeline": pipeline, "version": version, "features": list(FEATURES), "provenance": provenance, "metrics": metrics, "sklearn_version": sklearn.__version__}
    args.output_dir.mkdir(parents=True, exist_ok=True)
    model_path = args.output_dir / f"maintenance-model-{version}.joblib"
    joblib.dump(artifact, model_path)
    card = build_model_card(version, metrics, ", ".join(provenance))
    (args.output_dir / f"maintenance-model-{version}.model-card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")
    print(json.dumps({"artifact": str(model_path), "metrics": metrics, "provenance": provenance}, indent=2))


if __name__ == "__main__":
    main()
