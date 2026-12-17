"""Estimated VISUAL severity. Not an engineering measurement: bounding-box size says
nothing reliable about depth, and perspective/camera distance change apparent size."""
from app.core.config import SEVERITY_CONFIG

LEVELS = ["Low", "Medium", "High"]
DISCLAIMER = ("Estimated visual severity from a single image; not a confirmed engineering assessment. "
              "Camera distance and angle affect apparent size, and depth cannot be measured.")


def estimate_severity(dets: list[dict], img_w: int, img_h: int, road_condition: str | None = None,
                      cfg: dict = SEVERITY_CONFIG) -> dict:
    if not dets:
        return {"level": None, "explanation": "No pothole detected, so no severity was estimated.",
                "max_area_ratio": 0.0, "mean_confidence": None}
    img_area = float(img_w * img_h)
    ratios = [max(0.0, (d["x2"] - d["x1"]) * (d["y2"] - d["y1"])) / img_area for d in dets]
    max_ratio = max(ratios)
    mean_conf = sum(d["confidence"] for d in dets) / len(dets)

    idx = 0 if max_ratio < cfg["low_max_ratio"] else 1 if max_ratio < cfg["medium_max_ratio"] else 2
    reasons = [f"Largest detected pothole covers {max_ratio * 100:.1f}% of the image."]
    if len(dets) >= cfg["many_potholes"] and idx < 2:
        idx += 1
        reasons.append(f"{len(dets)} potholes detected in one frame (raised one level).")
    if road_condition in cfg["bump_conditions"] and idx < 2:
        idx += 1
        reasons.append(f"Reported road condition '{road_condition.replace('_', ' ')}' (raised one level).")
    if mean_conf < cfg["low_confidence"]:
        reasons.append(f"Mean detection confidence is low ({mean_conf:.2f}); verify manually.")
    return {"level": LEVELS[idx], "explanation": " ".join(reasons) + " " + DISCLAIMER,
            "max_area_ratio": round(max_ratio, 4), "mean_confidence": round(mean_conf, 4)}
