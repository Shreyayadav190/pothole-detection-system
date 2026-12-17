from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import routes_auth, routes_detect, routes_reports
from app.core.config import settings
from app.core.security import hash_password
from app.database.db import Base, SessionLocal, engine
from app.database import models  # noqa: F401  (registers tables)
from app.database.models import User
from app.ml.detector import detector
from app.ml.sentiment import sentiment_status


def init_db():
    """Create tables and seed the first administrator from .env."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        email = settings.ADMIN_EMAIL.lower()
        if not db.query(User).filter(User.email == email).first():
            db.add(User(name=settings.ADMIN_NAME, email=email,
                        hashed_password=hash_password(settings.ADMIN_PASSWORD), role="admin"))
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    init_db()
    detector.load()  # logs nothing fatal if the model is missing; /api/health reports it
    yield


app = FastAPI(title="Pothole Detection & Road Maintenance API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[settings.FRONTEND_ORIGIN], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])
settings.upload_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(settings.upload_path)), name="uploads")


@app.exception_handler(StarletteHTTPException)
async def http_error(_: Request, exc: StarletteHTTPException):
    if isinstance(exc.detail, dict) and "code" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})
    return JSONResponse(status_code=exc.status_code, content={"error": {"code": "http_error", "message": str(exc.detail)}})


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    msgs = [f'{".".join(str(p) for p in e["loc"][1:])}: {e["msg"]}' for e in exc.errors()]
    return JSONResponse(status_code=422, content={"error": {"code": "validation_error",
                        "message": "Please check the submitted fields.", "fields": msgs}})


@app.get("/api/health", tags=["system"])
def health():
    return {"status": "ok", "model_loaded": detector.is_ready(), "model_version": detector.version,
            "model_message": detector.error, "sentiment": sentiment_status()}


app.include_router(routes_auth.router)
app.include_router(routes_detect.router)
app.include_router(routes_reports.router)
