from app.core.config import PRIORITY_CONFIG as C


def compute_priority(severity: str | None, risk_points: int, sentiment: str | None) -> dict:
    """Transparent score for ranking reports for human review (0-100)."""
    sev = C["severity_points"].get(severity or "", 0)
    risk = min(risk_points, C["risk_points_cap"])
    tone = C["negative_sentiment_points"] if sentiment == "Negative" else 0  # positive never lowers score
    score = min(100, sev + risk + tone)
    label = "High" if score >= C["high_at"] else "Medium" if score >= C["medium_at"] else "Low"
    return {"score": score, "label": label,
            "breakdown": {"visual_severity_points": sev, "risk_indicator_points": risk, "negative_tone_points": tone}}
