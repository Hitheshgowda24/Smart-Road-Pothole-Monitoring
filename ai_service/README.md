# Smart-road AI service

The package contains deterministic fusion and severity logic, a truthful lazy Ultralytics RDD adapter, an optional scikit-learn maintenance model, and a standalone FastAPI boundary. Heavy dependencies are imported only when their features run.

## Standalone service

Set an internal service credential and run the long-lived service manually:

```powershell
$env:AI_SERVICE_KEY = "replace-with-an-internal-random-secret"
$env:RDD_WEIGHTS_PATH = "C:\path\to\compatible-rdd-weights.pt"
$env:MAINTENANCE_MODEL_PATH = "models\maintenance-demo-synthetic.joblib"
python -m uvicorn ai_service.api:app --host 127.0.0.1 --port 8100
```

OpenAPI is at `http://127.0.0.1:8100/docs`. `/v1/detect`, `/v1/fusion`, and `/v1/maintenance/predict` require `X-Service-Key` when `AI_SERVICE_KEY` is configured. `AI_SERVICE_ENVIRONMENT=production` refuses startup without a key. The main backend uses the same package in-process by default so local setup does not require a second server; the standalone API supports independent deployment.

## Vision

Configure `RDD_WEIGHTS_PATH` with compatible weights whose complete class set is exactly `D00`, `D10`, `D20`, and `D40`. Without a readable file and Ultralytics runtime, the API reports `model_unavailable`. Generic COCO predictions are never relabelled.

## Maintenance model

Synthetic data is for software demonstration only and cannot establish real-world accuracy:

```powershell
python -m ai_service.synthetic demo.csv --rows 500
python -m ai_service.training.train_maintenance demo.csv artifacts
python -m ai_service.training.evaluate_maintenance artifacts/maintenance-model-<version>.joblib demo.csv artifacts/evaluation.json
```

The train command uses grouped splitting by segment, persists a versioned pipeline, and writes a model card. Metrics are emitted only from actual evaluation runs.

## RDD2022 pipeline

```powershell
python -m ai_service.training.convert_rdd --help
python -m ai_service.training.validate_rdd --help
python -m ai_service.training.train_rdd --help
python -m ai_service.training.evaluate_rdd --help
```
