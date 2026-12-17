"""YOLO pothole detector. No fake output: if best.pt is missing, ModelUnavailable is raised."""
import datetime as dt
import threading

import cv2
import numpy as np

from app.core.config import settings


class ModelUnavailable(Exception):
    pass


class PotholeDetector:
    def __init__(self):
        self._model = None
        self._error: str | None = None
        self._lock = threading.Lock()
        self.version = "untrained"

    @property
    def error(self) -> str | None:
        return self._error

    def is_ready(self) -> bool:
        return self._model is not None

    def load(self) -> bool:
        path = settings.model_file
        if not path.exists():
            self._error = (f"Trained model not found at {path}. Train it with training/train.py "
                           "and copy best.pt there (see README).")
            return False
        try:
            from ultralytics import YOLO  # imported lazily: heavy dependency
            self._model = YOLO(str(path))
            mtime = dt.datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d")
            self.version = f"{path.name}@{mtime}"
            self._error = None
            return True
        except Exception as exc:  # noqa: BLE001
            self._model = None
            self._error = f"Model failed to load: {exc}"
            return False

    def predict(self, img: np.ndarray) -> list[dict]:
        if self._model is None and not self.load():
            raise ModelUnavailable(self._error)
        try:
            with self._lock:
                res = self._model.predict(img, conf=settings.DETECTION_CONFIDENCE,
                                          imgsz=settings.DETECTION_IMGSZ, verbose=False)[0]
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"Inference failed: {exc}") from exc
        out = []
        names = res.names
        for box in res.boxes:
            x1, y1, x2, y2 = [float(v) for v in box.xyxy[0].tolist()]
            out.append({"label": names[int(box.cls[0])], "confidence": round(float(box.conf[0]), 4),
                        "x1": round(x1, 1), "y1": round(y1, 1), "x2": round(x2, 1), "y2": round(y2, 1)})
        return out


def draw_detections(img: np.ndarray, dets: list[dict]) -> np.ndarray:
    out = img.copy()
    thick = max(2, int(round(min(out.shape[:2]) / 250)))
    for d in dets:
        p1, p2 = (int(d["x1"]), int(d["y1"])), (int(d["x2"]), int(d["y2"]))
        cv2.rectangle(out, p1, p2, (5, 183, 242), thick)  # BGR amber
        text = f'{d["label"]} {d["confidence"]:.2f}'
        scale = max(0.5, min(out.shape[:2]) / 900)
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 1)
        y = max(p1[1], th + 6)
        cv2.rectangle(out, (p1[0], y - th - 6), (p1[0] + tw + 6, y), (5, 183, 242), -1)
        cv2.putText(out, text, (p1[0] + 3, y - 4), cv2.FONT_HERSHEY_SIMPLEX, scale, (30, 30, 30), 1, cv2.LINE_AA)
    return out


detector = PotholeDetector()
