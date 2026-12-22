"""Truthful Ultralytics adapter for RDD damage detection."""

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

RDD_CLASSES = frozenset({"D00", "D10", "D20", "D40"})


class ModelUnavailableError(RuntimeError):
    """Raised when compatible RDD weights or runtime are unavailable."""


class InvalidRDDModelError(RuntimeError):
    """Raised when configured weights do not expose the expected RDD labels."""


@dataclass(frozen=True)
class VisionDetection:
    class_code: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float


@dataclass(frozen=True)
class VisionResult:
    status: str
    detections: list[VisionDetection]
    annotated_path: str | None
    metadata: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "detections": [asdict(item) for item in self.detections],
            "annotated_path": self.annotated_path,
            "metadata": self.metadata,
        }


class UltralyticsRDDAdapter:
    """Load and execute compatible RDD weights only when inference is requested."""

    def __init__(self, weights_path: str | Path | None, confidence: float = 0.25):
        self.weights_path = Path(weights_path).resolve() if weights_path else None
        self.confidence = confidence
        self._model: Any = None

    @property
    def available(self) -> bool:
        if not self.weights_path or not self.weights_path.is_file():
            return False
        try:
            import ultralytics  # noqa: F401
        except ImportError:
            return False
        return True

    def _load(self) -> Any:
        if not self.weights_path or not self.weights_path.is_file():
            raise ModelUnavailableError("model_unavailable: compatible RDD weights are not configured")
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise ModelUnavailableError("model_unavailable: Ultralytics is not installed") from exc
        if self._model is None:
            self._model = YOLO(str(self.weights_path))
            names = set(self._name_map(self._model.names).values())
            if names != RDD_CLASSES:
                self._model = None
                raise InvalidRDDModelError(
                    "Configured weights must expose exactly the RDD labels D00/D10/D20/D40"
                )
        return self._model

    @staticmethod
    def _name_map(names: Any) -> dict[int, str]:
        if isinstance(names, dict):
            return {int(k): str(v) for k, v in names.items()}
        return {index: str(value) for index, value in enumerate(names)}

    def predict(self, image_path: str | Path, annotated_path: str | Path) -> VisionResult:
        model = self._load()
        results = model.predict(source=str(image_path), conf=self.confidence, verbose=False)
        if not results:
            raise RuntimeError("Ultralytics returned no result object")
        result = results[0]
        names = self._name_map(result.names)
        detections: list[VisionDetection] = []
        boxes = result.boxes
        if boxes is not None:
            for class_id, confidence, coords in zip(
                boxes.cls.tolist(), boxes.conf.tolist(), boxes.xyxy.tolist(), strict=True
            ):
                code = names[int(class_id)]
                if code not in RDD_CLASSES:
                    raise InvalidRDDModelError(f"Model emitted unsupported class {code!r}")
                detections.append(
                    VisionDetection(code, float(confidence), *(float(value) for value in coords))
                )
        output = Path(annotated_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        # Results.save uses Ultralytics' own image stack and preserves real annotations.
        result.save(filename=str(output))
        return VisionResult(
            status="processed",
            detections=detections,
            annotated_path=str(output),
            metadata={
                "adapter": "ultralytics",
                "weights": self.weights_path.name,
                "confidence_threshold": self.confidence,
                "classes": sorted(RDD_CLASSES),
            },
        )
