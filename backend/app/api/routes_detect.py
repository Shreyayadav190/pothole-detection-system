from fastapi import APIRouter, File, UploadFile

from app.core.config import settings
from app.ml.detector import ModelUnavailable, detector, draw_detections
from app.ml.recommend import recommend
from app.ml.severity import estimate_severity
from app.schemas import ComplaintIn
from app.ml.sentiment import analyze_complaint
from app.services.storage import api_error, public_url, read_image, save_image

router = APIRouter(prefix="/api", tags=["detection"])


def run_detection(img):
    """Shared by /detect and /reports. Raises HTTPException 503/500 on model problems."""
    try:
        return detector.predict(img)
    except ModelUnavailable as exc:
        raise api_error(503, "model_unavailable", str(exc))
    except RuntimeError as exc:
        raise api_error(500, "inference_error", str(exc))


@router.post("/detect")
async def detect(file: UploadFile = File(...)):
    img = await read_image(file)
    dets = run_detection(img)
    h, w = img.shape[:2]
    sev = estimate_severity(dets, w, h)
    rec = recommend(sev["level"], None, "Normal", [], bool(dets))
    original = save_image(img, "detect")
    annotated = save_image(draw_detections(img, dets), "detect")
    return {
        "count": len(dets), "detections": dets, "image_width": w, "image_height": h,
        "severity": sev["level"], "severity_explanation": sev["explanation"],
        "mean_confidence": sev["mean_confidence"], "recommendation": rec,
        "original_url": public_url(original), "annotated_url": public_url(annotated),
        "model_version": detector.version, "confidence_threshold": settings.DETECTION_CONFIDENCE,
        "message": None if dets else "No pothole detected in this image.",
    }


@router.post("/analyze-complaint")
def analyze(body: ComplaintIn):
    return analyze_complaint(body.text)
