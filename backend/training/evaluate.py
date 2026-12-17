"""Evaluate the trained model on the held-out TEST split and save the measured metrics.
Run from backend/:  python training/evaluate.py
"""
import argparse
import json
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", type=Path, default=BACKEND / "models" / "best.pt")
    ap.add_argument("--data", type=Path, default=BACKEND / "datasets" / "pothole" / "data.yaml")
    ap.add_argument("--split", default="test", choices=["val", "test"])
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--device", default=None)
    a = ap.parse_args()
    if not a.weights.exists():
        raise SystemExit(f"{a.weights} not found: the model has not been trained yet.")

    from ultralytics import YOLO

    m = YOLO(str(a.weights)).val(data=str(a.data), split=a.split, imgsz=a.imgsz, device=a.device, plots=True,
                                 project=str(BACKEND / "training" / "runs"), name=f"eval_{a.split}", exist_ok=True)
    p, r = float(m.box.mp), float(m.box.mr)
    result = {"split": a.split, "precision": p, "recall": r, "f1": (2 * p * r / (p + r)) if p + r else 0.0,
              "mAP50": float(m.box.map50), "mAP50_95": float(m.box.map)}
    out = BACKEND / "training" / "runs" / f"eval_{a.split}" / "metrics.json"
    out.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    print(f"Saved to {out} (confusion_matrix.png, PR curves are in the same folder)")


if __name__ == "__main__":
    main()
