from ai_service.maintenance import MaintenanceFeatures, MaintenancePredictor, rule_baseline


def test_rule_baseline_is_bounded_and_transparent():
    low = rule_baseline(MaintenanceFeatures(0, 0, 0, 0, 0))
    high = rule_baseline(MaintenanceFeatures(1, 1, 100, 100, 5000))
    assert low.method == "rule_baseline" and low.risk_score == 0
    assert high.risk_score == 1 and high.risk_level == "critical"


def test_missing_model_uses_baseline(tmp_path):
    decision = MaintenancePredictor(tmp_path / "missing.joblib").predict(MaintenanceFeatures(0.5, 0.5, 5, 2, 100))
    assert decision.method == "rule_baseline" and decision.model_version is None


def test_random_forest_train_persist_reload_when_dependencies_available(tmp_path):
    pytest = __import__("pytest")
    pytest.importorskip("sklearn")
    pytest.importorskip("joblib")
    import joblib
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    from ai_service.maintenance import FEATURES

    x = [[i / 20, i / 20, i, i // 2, i * 20] for i in range(20)]
    y = [int(i >= 10) for i in range(20)]
    pipeline = Pipeline([("scale", StandardScaler()), ("forest", RandomForestClassifier(n_estimators=10, random_state=7))])
    pipeline.fit(x, y)
    path = tmp_path / "maintenance-model-test.joblib"
    joblib.dump({"pipeline": pipeline, "version": "test-v1", "features": list(FEATURES), "provenance": ["test_fixture"]}, path)
    features = MaintenanceFeatures(0.8, 0.8, 16, 8, 320)
    before = float(pipeline.predict_proba([features.vector()])[0][1])
    decision = MaintenancePredictor(path).predict(features)
    assert decision.method == "random_forest" and decision.model_version == "test-v1"
    assert decision.risk_score == round(before, 6)
