import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = os.path.join(_tmp, "uploads")
os.environ["MODEL_PATH"] = os.path.join(_tmp, "missing_model.pt")  # model deliberately absent
os.environ["SENTIMENT_BACKEND"] = "vader"  # no large downloads during tests
os.environ["ADMIN_EMAIL"] = "admin@test.com"
os.environ["ADMIN_PASSWORD"] = "AdminPass123!"

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def jpg_bytes():
    img = np.full((480, 640, 3), 90, np.uint8)
    cv2.circle(img, (320, 300), 40, (20, 20, 20), -1)
    return cv2.imencode(".jpg", img)[1].tobytes()


@pytest.fixture()
def admin_headers(client):
    r = client.post("/api/auth/login", data={"username": "admin@test.com", "password": "AdminPass123!"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def fake_detector(monkeypatch):
    """TEST DOUBLE ONLY: lets API logic be tested without trained weights. Never used by the app itself."""
    from app.ml import detector as d

    def make(dets):
        monkeypatch.setattr(d.detector, "predict", lambda img: dets)
        monkeypatch.setattr(d.detector, "version", "test-double")
    return make
