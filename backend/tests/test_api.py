from app.ml.priority import compute_priority
from app.ml.recommend import recommend
from app.ml.sentiment import analyze_complaint
from app.ml.severity import estimate_severity

BIG = {"label": "pothole", "confidence": 0.9, "x1": 100, "y1": 100, "x2": 400, "y2": 400}   # 29% of 640x480
SMALL = {"label": "pothole", "confidence": 0.7, "x1": 10, "y1": 10, "x2": 60, "y2": 60}      # <1%


def files(b, name="r.jpg", mime="image/jpeg"):
    return {"file": (name, b, mime)}


# ---------- health / detection endpoint ----------
def test_health(client):
    j = client.get("/api/health").json()
    assert j["status"] == "ok" and j["model_loaded"] is False and "not found" in j["model_message"]


def test_detect_without_model_returns_503(client, jpg_bytes):
    r = client.post("/api/detect", files=files(jpg_bytes))
    assert r.status_code == 503 and r.json()["error"]["code"] == "model_unavailable"


def test_detect_invalid_format(client):
    r = client.post("/api/detect", files=files(b"hello", "x.txt", "text/plain"))
    assert r.status_code == 415


def test_detect_empty_and_corrupted(client):
    assert client.post("/api/detect", files=files(b"")).json()["error"]["code"] == "empty_file"
    assert client.post("/api/detect", files=files(b"not-an-image")).json()["error"]["code"] == "corrupted_image"


def test_detect_valid_multiple_and_none(client, jpg_bytes, fake_detector):
    fake_detector([BIG, SMALL])
    j = client.post("/api/detect", files=files(jpg_bytes)).json()
    assert j["count"] == 2 and j["severity"] == "High" and j["annotated_url"].startswith("/uploads/")
    fake_detector([])
    j = client.post("/api/detect", files=files(jpg_bytes)).json()
    assert j["count"] == 0 and j["severity"] is None and "No pothole" in j["message"]


# ---------- severity / recommendation / priority ----------
def test_severity_rules():
    assert estimate_severity([SMALL], 640, 480)["level"] == "Low"
    assert estimate_severity([SMALL] * 3, 640, 480)["level"] == "Medium"      # many potholes bump
    assert estimate_severity([SMALL], 640, 480, "waterlogged")["level"] == "Medium"
    low_conf = dict(SMALL, confidence=0.2)
    assert "low" in estimate_severity([low_conf], 640, 480)["explanation"].lower()


def test_recommendations():
    assert "urgent human review" in recommend("High", None, "Normal", [], True)["suggested_action"].lower()
    assert "patch repair" in recommend("Medium", None, "Normal", [], True)["suggested_action"].lower()
    assert "monitoring" in recommend("Low", None, "Normal", [], True)["suggested_action"].lower()
    assert "engineer" in recommend("Low", None, "Normal", [], True)["rationale"]


def test_priority_positive_tone_never_lowers():
    pos = compute_priority("High", 30, "Positive")["score"]
    neg = compute_priority("High", 30, "Negative")["score"]
    assert pos <= neg and pos >= compute_priority("High", 30, None)["score"]


# ---------- complaint analysis ----------
def test_complaint_example_is_urgent(client):
    text = ("The pothole near the school is very dangerous. Two-wheelers are slipping, "
            "and someone may get seriously injured.")
    j = client.post("/api/analyze-complaint", json={"text": text}).json()
    assert j["urgency"] == "Urgent"
    keys = {r["key"] for r in j["risk_indicators"]}
    assert {"school_or_hospital", "accident_or_injury"} <= keys
    assert j["sentiment"] in {"Negative", "Neutral", "Positive", "Unavailable"}


def test_complaint_mild_is_normal():
    assert analyze_complaint("There is a small hole on the lane near my house.")["urgency"] == "Normal"


# ---------- reports, auth, status ----------
def create(client, jpg_bytes, **extra):
    data = {"road_name": "MG Road", "city": "Mumbai", "description": "Big pothole near the school, bikes slipping.",
            "latitude": "19.07", "longitude": "72.87", "road_condition": "wet", **extra}
    return client.post("/api/reports", data=data, files={"image": ("p.jpg", jpg_bytes, "image/jpeg")})


def test_report_with_model_unavailable_is_saved_with_warning(client, jpg_bytes):
    r = create(client, jpg_bytes)
    assert r.status_code == 201 and "unavailable" in r.json()["warning"].lower()
    assert r.json()["analysis"]["urgency"] in ("Elevated", "Urgent")


def test_report_lifecycle(client, jpg_bytes, admin_headers, fake_detector):
    fake_detector([BIG])
    rep = create(client, jpg_bytes, contact="a@b.com").json()
    rid = rep["id"]
    assert rep["severity"] == "High" and "contact" not in rep
    # public detail hides contact; admin sees it
    assert "contact" not in client.get(f"/api/reports/{rid}").json()
    assert client.get(f"/api/reports/{rid}", headers=admin_headers).json()["contact"] == "a@b.com"
    # authorization failures
    assert client.patch(f"/api/reports/{rid}/status", json={"status": "Resolved"}).status_code == 401
    u = client.post("/api/auth/register", json={"name": "Citizen", "email": "c@x.com", "password": "password123"}).json()
    h = {"Authorization": f"Bearer {u['access_token']}"}
    assert client.patch(f"/api/reports/{rid}/status", json={"status": "Resolved"}, headers=h).status_code == 403
    assert client.get("/api/reports/export/csv", headers=h).status_code == 403
    # admin status change + history
    r = client.patch(f"/api/reports/{rid}/status", json={"status": "In Progress", "notes": "Crew assigned"}, headers=admin_headers)
    assert r.status_code == 200 and r.json()["status"] == "In Progress"
    assert client.patch(f"/api/reports/{rid}/status", json={"status": "Bogus"}, headers=admin_headers).status_code == 422
    # severity correction
    r = client.patch(f"/api/reports/{rid}/review", json={"severity": "Medium", "priority": "High", "notes": "Checked"}, headers=admin_headers).json()
    assert r["severity"] == "Medium" and r["ai_severity"] == "High" and r["reviewed"] is True
    assert len(r["history"]) >= 3
    # feedback + csv + listing + stats
    assert client.post(f"/api/reports/{rid}/feedback", json={"rating": 4, "comment": "Fixed fast"}).status_code == 201
    assert "MG Road" in client.get("/api/reports/export/csv", headers=admin_headers).text
    lst = client.get("/api/reports", params={"severity": "Medium", "city": "mumbai"}).json()
    assert lst["total"] >= 1 and all(i["severity"] == "Medium" for i in lst["items"])
    stats = client.get("/api/dashboard/stats").json()
    assert stats["total_reports"] >= 1 and stats["severity"]["Medium"] >= 1


def test_report_validation(client, jpg_bytes):
    r = client.post("/api/reports", data={"road_name": "A", "city": "M", "description": "x"},
                    files={"image": ("p.jpg", jpg_bytes, "image/jpeg")})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"
    r = create(client, jpg_bytes, road_condition="lava")
    assert r.status_code == 422
    r = client.post("/api/reports", data={"road_name": "MG Road", "city": "Mumbai", "description": "pothole here"},
                    files={"image": ("p.txt", b"abc", "text/plain")})
    assert r.status_code == 415


def test_login_failure(client):
    assert client.post("/api/auth/login", data={"username": "admin@test.com", "password": "wrong"}).status_code == 401
