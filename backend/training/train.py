"""Fine-tune a pretrained Ultralytics YOLO model on the prepared pothole dataset.

Examples (run from backend/):
  python training/train.py --epochs 50 --batch 16 --device 0        # NVIDIA GPU
  python training/train.py --epochs 30 --batch 8 --device cpu       # CPU (slow)
  python training/train.py --resume                                  # continue an interrupted run
"""
import argparse
import json
import shutil
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
RUNS = BACKEND / "training" / "runs"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=BACKEND / "datasets" / "pothole" / "data.yaml")
    ap.add_argument("--weights", default="yolov8n.pt", help="pretrained weights (downloaded automatically), e.g. yolov8s.pt")
    ap.add_argument("--epochs", type=int, default=50)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default=None, help="'0' for first GPU, 'cpu' otherwise (auto if omitted)")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--patience", type=int, default=15)
    ap.add_argument("--name", default="pothole")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()

    from ultralytics import YOLO

    last = RUNS / a.name / "weights" / "last.pt"
    if a.resume:
        if not last.exists():
            raise SystemExit(f"Nothing to resume: {last} not found.")
        YOLO(str(last)).train(resume=True)
    else:
        if not a.data.exists():
            raise SystemExit(f"{a.data} not found. Run prepare_dataset.py first.")
        model = YOLO(a.weights)  # transfer learning from COCO-pretrained weights
        model.train(data=str(a.data), epochs=a.epochs, imgsz=a.imgsz, batch=a.batch, device=a.device,
                    workers=a.workers, patience=a.patience, project=str(RUNS), name=a.name, exist_ok=True,
                    plots=True, save=True, cos_lr=True)

    best = RUNS / a.name / "weights" / "best.pt"
    if not best.exists():
        raise SystemExit("Training did not produce best.pt.")
    target = BACKEND / "models" / "best.pt"
    target.parent.mkdir(exist_ok=True)
    shutil.copy2(best, target)
    (BACKEND / "models" / "MODEL_INFO.json").write_text(json.dumps(
        {"base_weights": a.weights, "epochs_requested": a.epochs, "imgsz": a.imgsz, "data": str(a.data)}, indent=2))
    print(f"Best model copied to {target}\nTraining curves/metrics: {RUNS / a.name} (results.csv, results.png)")
    print("Now run: python training/evaluate.py")


if __name__ == "__main__":
    main()
