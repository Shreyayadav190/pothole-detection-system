"""Complaint analysis: sentiment (replaceable backend) + transparent rule-based risk indicators.
Sentiment = emotional tone only. Urgency comes from explicit risk indicators, never from tone.
Limitations: English only; keyword rules ignore negation ("no accident") and sarcasm."""
import re
import threading

from app.core.config import RISK_RULES, URGENCY_THRESHOLDS, settings


class SentimentBackend:
    """Interface: subclass and return (label, score, model_name) to add Hindi/other languages later."""
    name = "none"

    def predict(self, text: str):  # -> (label, score)
        raise NotImplementedError


class TransformerBackend(SentimentBackend):
    def __init__(self, model_name: str):
        from transformers import pipeline
        self.name = model_name
        self.pipe = pipeline("sentiment-analysis", model=model_name)

    def predict(self, text):
        r = self.pipe(text, truncation=True, max_length=512)[0]
        label = r["label"].lower()
        label = {"label_0": "negative", "label_1": "neutral", "label_2": "positive"}.get(label, label)
        return label.capitalize(), float(r["score"])


class VaderBackend(SentimentBackend):
    name = "VADER (lexicon baseline)"

    def __init__(self):
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        self.an = SentimentIntensityAnalyzer()

    def predict(self, text):
        c = self.an.polarity_scores(text)["compound"]
        return ("Positive" if c >= 0.05 else "Negative" if c <= -0.05 else "Neutral"), abs(c)


_backend: SentimentBackend | None = None
_error: str | None = None
_tried = False
_lock = threading.Lock()


def _get_backend() -> SentimentBackend | None:
    global _backend, _error, _tried
    with _lock:
        if _tried:
            return _backend
        _tried = True
        mode = settings.SENTIMENT_BACKEND.lower()
        errs = []
        if mode in ("auto", "transformers"):
            try:
                _backend = TransformerBackend(settings.SENTIMENT_MODEL)
                return _backend
            except Exception as exc:  # noqa: BLE001
                errs.append(f"transformers: {exc}")
        if mode in ("auto", "vader"):
            try:
                _backend = VaderBackend()
                return _backend
            except Exception as exc:  # noqa: BLE001
                errs.append(f"vader: {exc}")
        _error = "; ".join(errs) or "no sentiment backend configured"
        return None


def sentiment_status() -> dict:
    b = _get_backend()
    return {"available": b is not None, "model": b.name if b else None, "error": _error}


def find_risk_indicators(text: str) -> list[dict]:
    found = []
    for key, (pattern, points, label) in RISK_RULES.items():
        m = re.findall(pattern, text, flags=re.IGNORECASE)
        if m:
            kw = sorted({(x if isinstance(x, str) else next((y for y in x if y), "")).lower() for x in m})
            found.append({"key": key, "label": label, "points": points, "keywords": kw})
    return found


def analyze_complaint(text: str) -> dict:
    text = (text or "").strip()
    risks = find_risk_indicators(text)
    points = sum(r["points"] for r in risks)
    urgency = ("Urgent" if points >= URGENCY_THRESHOLDS["urgent"]
               else "Elevated" if points >= URGENCY_THRESHOLDS["elevated"] else "Normal")

    backend = _get_backend()
    label, score, model = "Unavailable", None, "unavailable"
    if backend is not None and text:
        try:
            label, score = backend.predict(text)
            model = backend.name
        except Exception as exc:  # noqa: BLE001
            label, model = "Unavailable", f"error: {exc}"

    parts = [f"Sentiment (emotional tone only): {label}."]
    if risks:
        parts.append("Urgency is based on risk indicators: " + "; ".join(r["label"] for r in risks) + ".")
    else:
        parts.append("No explicit safety-risk indicators were found in the text.")
    parts.append(f"Urgency: {urgency}. This is a ranking aid for human review, not a safety determination.")
    return {"sentiment": label, "sentiment_score": score, "urgency": urgency, "risk_points": points,
            "risk_indicators": risks, "explanation": " ".join(parts), "model_version": model}
