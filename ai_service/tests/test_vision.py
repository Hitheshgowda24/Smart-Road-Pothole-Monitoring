from pathlib import Path
from types import SimpleNamespace

import pytest

from ai_service.vision import ModelUnavailableError, UltralyticsRDDAdapter


class Values:
    def __init__(self, values): self.values = values
    def tolist(self): return self.values


class FakeResult:
    names = {0: "D00", 1: "D40"}
    boxes = SimpleNamespace(cls=Values([0, 1]), conf=Values([0.9, 0.8]), xyxy=Values([[1, 2, 3, 4], [5, 6, 7, 8]]))
    def save(self, filename): Path(filename).write_bytes(b"real-annotated-output")


class FakeModel:
    names = FakeResult.names
    def predict(self, **kwargs): return [FakeResult()]


def test_unavailable_without_weights(tmp_path):
    adapter = UltralyticsRDDAdapter(None)
    assert adapter.available is False
    with pytest.raises(ModelUnavailableError, match="model_unavailable"):
        adapter.predict(tmp_path / "image.jpg", tmp_path / "out.jpg")


def test_mocked_real_output_is_validated_and_annotated(tmp_path, monkeypatch):
    weights = tmp_path / "rdd.pt"; weights.write_bytes(b"fixture")
    adapter = UltralyticsRDDAdapter(weights)
    monkeypatch.setattr(adapter, "_load", lambda: FakeModel())
    result = adapter.predict(tmp_path / "image.jpg", tmp_path / "out.jpg")
    assert [item.class_code for item in result.detections] == ["D00", "D40"]
    assert Path(result.annotated_path).read_bytes() == b"real-annotated-output"
    assert result.metadata["weights"] == "rdd.pt"
