# Model artifacts

`maintenance-demo-synthetic.joblib` is a versioned RandomForest software-demonstration artifact trained by this repository with scikit-learn 1.9.1 on 500 deterministic synthetic rows (`seed=42`). Its model card records the grouped holdout metrics and the provenance `synthetic_demo_only_not_real_validation`.

This artifact proves model training, persistence, loading, and API prediction. Its metrics are not evidence of field performance and must not support real maintenance decisions. Retrain on labelled road-segment history and point `MAINTENANCE_MODEL_PATH` to the new artifact for a real study.

Joblib artifacts use Python pickle internally. Load only artifacts produced by a trusted workflow. The backend does not load this demo artifact unless its path is explicitly configured.

RDD2022 vision weights are not included because no RDD2022 training was performed in this workspace. Configure `RDD_WEIGHTS_PATH` only with compatible weights exposing exactly D00, D10, D20, and D40.
