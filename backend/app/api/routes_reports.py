import csv
import io
from datetime import date, datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user, require_admin
from app.api.routes_detect import run_detection
from app.database.db import get_db
from app.database.models import (CLOSED_STATUSES, STATUSES, ComplaintAnalysis, Detection, Feedback, Report,
                                 RepairHistory, RepairRecommendation, User)
from app.ml.detector import detector, draw_detections
from app.ml.priority import compute_priority
from app.ml.recommend import recommend
from app.ml.sentiment import analyze_complaint
from app.ml.severity import estimate_severity
from app.schemas import FeedbackIn, ReviewIn, StatusIn
from app.services.storage import api_error, public_url, read_image, save_image

router = APIRouter(prefix="/api", tags=["reports"])
ROAD_CONDITIONS = {"unknown", "dry", "wet", "waterlogged", "damaged_edges"}
SEVERITIES = {"Low", "Medium", "High"}
PRIORITIES = {"Low", "Medium", "High", "Critical"}


def effective_severity(r: Report):
    return r.admin_severity or (r.detection.severity if r.detection else None)


def summary(r: Report) -> dict:
    return {"id": r.id, "road_name": r.road_name, "city": r.city, "status": r.status,
            "created_at": r.created_at.isoformat(), "severity": effective_severity(r),
            "ai_severity": r.detection.severity if r.detection else None,
            "pothole_count": r.detection.count if r.detection else None,
            "priority_score": r.priority_score, "priority": r.admin_priority,
            "urgency": r.analysis.urgency if r.analysis else None,
            "latitude": r.latitude, "longitude": r.longitude, "thumb": public_url(r.image_path)}


def detail(r: Report, admin: bool) -> dict:
    d = summary(r)
    d.update({
        "reporter_name": r.reporter_name, "description": r.description, "road_condition": r.road_condition,
        "image_url": public_url(r.image_path), "annotated_url": public_url(r.annotated_path),
        "admin_severity": r.admin_severity, "admin_notes": r.admin_notes, "reviewed": r.reviewed,
        "priority_breakdown": r.priority_breakdown,
        "detection": None if not r.detection else {
            "model_version": r.detection.model_version, "count": r.detection.count, "boxes": r.detection.boxes,
            "mean_confidence": r.detection.mean_confidence, "severity": r.detection.severity,
            "severity_explanation": r.detection.severity_explanation,
            "inferred_at": r.detection.inferred_at.isoformat()},
        "analysis": None if not r.analysis else {
            "sentiment": r.analysis.sentiment, "sentiment_score": r.analysis.sentiment_score,
            "urgency": r.analysis.urgency, "risk_indicators": r.analysis.risk_indicators,
            "explanation": r.analysis.explanation, "model_version": r.analysis.model_version},
        "recommendation": None if not r.recommendation else {
            "suggested_action": r.recommendation.suggested_action, "rationale": r.recommendation.rationale,
            "review_status": r.recommendation.review_status},
        "history": [{"previous_status": h.previous_status, "new_status": h.new_status, "notes": h.notes,
                     "updated_by": h.updated_by, "timestamp": h.timestamp.isoformat()} for h in r.history],
        "feedback_count": len(r.feedback),
    })
    if admin:
        d["contact"] = r.contact
        d["feedback"] = [{"name": f.name, "rating": f.rating, "comment": f.comment,
                          "created_at": f.created_at.isoformat()} for f in r.feedback]
    return d


def filtered_query(db: Session, severity, status, city, date_from, date_to, q=None):
    query = db.query(Report).outerjoin(Detection, Detection.report_id == Report.id)
    if severity:
        query = query.filter(func.coalesce(Report.admin_severity, Detection.severity) == severity)
    if status:
        query = query.filter(Report.status == status)
    if city:
        query = query.filter(func.lower(Report.city).contains(city.lower()))
    if date_from:
        query = query.filter(Report.created_at >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        query = query.filter(Report.created_at < datetime.combine(date_to + timedelta(days=1), datetime.min.time()))
    if q:
        query = query.filter(Report.road_name.ilike(f"%{q}%"))
    return query


@router.post("/reports", status_code=201)
async def create_report(
    road_name: str = Form(..., min_length=2, max_length=255),
    city: str = Form(..., min_length=2, max_length=120),
    description: str = Form(..., min_length=5, max_length=3000),
    image: UploadFile = File(...),
    reporter_name: Optional[str] = Form(None, max_length=120),
    contact: Optional[str] = Form(None, max_length=255),
    latitude: Optional[float] = Form(None, ge=-90, le=90),
    longitude: Optional[float] = Form(None, ge=-180, le=180),
    road_condition: str = Form("unknown"),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    if road_condition not in ROAD_CONDITIONS:
        raise api_error(422, "invalid_road_condition", f"road_condition must be one of {sorted(ROAD_CONDITIONS)}")
    if (latitude is None) != (longitude is None):
        raise api_error(422, "invalid_coordinates", "Provide both latitude and longitude, or neither.")
    img = await read_image(image)
    h, w = img.shape[:2]

    # Detection: if the model is not available the report is still saved (flagged for manual review).
    dets, det_error = None, None
    try:
        dets = run_detection(img)
    except Exception as exc:  # HTTPException from run_detection
        det_error = getattr(exc, "detail", {}).get("message", str(exc)) if hasattr(exc, "detail") else str(exc)

    rel = save_image(img, "reports")
    ann = save_image(draw_detections(img, dets), "reports") if dets is not None else None
    analysis = analyze_complaint(description)
    sev = estimate_severity(dets or [], w, h, road_condition) if dets is not None else {
        "level": None, "explanation": f"Image analysis unavailable: {det_error}", "mean_confidence": None}
    rec = recommend(sev["level"], road_condition, analysis["urgency"],
                    [r["label"] for r in analysis["risk_indicators"]], bool(dets))
    prio = compute_priority(sev["level"], analysis["risk_points"], analysis["sentiment"])

    r = Report(reporter_id=user.id if user else None, reporter_name=(reporter_name or (user.name if user else None)),
               contact=contact, road_name=road_name.strip(), city=city.strip(), latitude=latitude,
               longitude=longitude, image_path=rel, annotated_path=ann, description=description.strip(),
               road_condition=road_condition, status="Submitted", priority_score=prio["score"],
               priority_breakdown=prio["breakdown"])
    db.add(r)
    db.flush()
    if dets is not None:
        db.add(Detection(report_id=r.id, model_version=detector.version, count=len(dets), boxes=dets,
                         mean_confidence=sev["mean_confidence"], severity=sev["level"],
                         severity_explanation=sev["explanation"], image_width=w, image_height=h))
    db.add(ComplaintAnalysis(report_id=r.id, sentiment=analysis["sentiment"], sentiment_score=analysis["sentiment_score"],
                             urgency=analysis["urgency"], risk_indicators=analysis["risk_indicators"],
                             explanation=analysis["explanation"], model_version=analysis["model_version"]))
    db.add(RepairRecommendation(report_id=r.id, suggested_action=rec["suggested_action"], rationale=rec["rationale"]))
    db.add(RepairHistory(report_id=r.id, previous_status=None, new_status="Submitted",
                         notes="Report submitted" + (f" (image analysis unavailable: {det_error})" if det_error else ""),
                         updated_by=user.name if user else "citizen"))
    db.commit()
    db.refresh(r)
    out = detail(r, admin=False)
    out["warning"] = f"Image analysis was unavailable: {det_error}" if det_error else None
    return out


@router.get("/reports")
def list_reports(
    page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=100),
    severity: Optional[str] = None, status: Optional[str] = None, city: Optional[str] = None,
    date_from: Optional[date] = None, date_to: Optional[date] = None, q: Optional[str] = None,
    sort: str = Query("newest", pattern="^(newest|priority)$"),
    db: Session = Depends(get_db),
):
    query = filtered_query(db, severity, status, city, date_from, date_to, q)
    total = query.count()
    order = Report.priority_score.desc() if sort == "priority" else Report.created_at.desc()
    rows = query.order_by(order, Report.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "items": [summary(r) for r in rows]}


@router.get("/reports/export/csv")
def export_csv(db: Session = Depends(get_db), admin: User = Depends(require_admin),
               severity: Optional[str] = None, status: Optional[str] = None, city: Optional[str] = None,
               date_from: Optional[date] = None, date_to: Optional[date] = None):
    rows = filtered_query(db, severity, status, city, date_from, date_to).order_by(Report.id).all()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "created_at", "road_name", "city", "latitude", "longitude", "status", "severity",
                "ai_severity", "pothole_count", "urgency", "sentiment", "priority_score", "admin_priority",
                "reviewed", "contact", "description"])
    for r in rows:
        s = summary(r)

        def safe(v):  # neutralise spreadsheet formula injection
            v = "" if v is None else str(v)
            return "'" + v if v[:1] in ("=", "+", "-", "@") else v
        w.writerow([r.id, s["created_at"], safe(r.road_name), safe(r.city), r.latitude, r.longitude, r.status,
                    s["severity"], s["ai_severity"], s["pothole_count"], s["urgency"],
                    r.analysis.sentiment if r.analysis else "", r.priority_score, r.admin_priority, r.reviewed,
                    safe(r.contact), safe(r.description)])
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=pothole_reports.csv"})


@router.get("/reports/{report_id}")
def get_report(report_id: int, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    r = db.get(Report, report_id)
    if not r:
        raise api_error(404, "not_found", "Report not found.")
    return detail(r, admin=bool(user and user.role == "admin"))


def _log(db, r: Report, new_status: str, notes: str | None, who: str):
    db.add(RepairHistory(report_id=r.id, previous_status=r.status, new_status=new_status, notes=notes, updated_by=who))


@router.patch("/reports/{report_id}/status")
def update_status(report_id: int, body: StatusIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    r = db.get(Report, report_id)
    if not r:
        raise api_error(404, "not_found", "Report not found.")
    if body.status not in STATUSES:
        raise api_error(422, "invalid_status", f"status must be one of {STATUSES}")
    _log(db, r, body.status, body.notes, admin.name)
    r.status = body.status
    db.commit()
    db.refresh(r)
    return detail(r, admin=True)


@router.patch("/reports/{report_id}/review")
def review_report(report_id: int, body: ReviewIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    r = db.get(Report, report_id)
    if not r:
        raise api_error(404, "not_found", "Report not found.")
    changes = []
    if body.severity is not None:
        if body.severity not in SEVERITIES:
            raise api_error(422, "invalid_severity", f"severity must be one of {sorted(SEVERITIES)}")
        r.admin_severity = body.severity
        changes.append(f"severity set to {body.severity}")
    if body.priority is not None:
        if body.priority not in PRIORITIES:
            raise api_error(422, "invalid_priority", f"priority must be one of {sorted(PRIORITIES)}")
        r.admin_priority = body.priority
        changes.append(f"priority set to {body.priority}")
    if body.notes is not None:
        r.admin_notes = body.notes
        changes.append("repair notes updated")
    r.reviewed = True if body.reviewed is None else body.reviewed
    if r.recommendation:
        r.recommendation.review_status = "Reviewed by administrator"
    if changes:
        _log(db, r, r.status, "Admin review: " + ", ".join(changes), admin.name)
    db.commit()
    db.refresh(r)
    return detail(r, admin=True)


@router.post("/reports/{report_id}/feedback", status_code=201)
def add_feedback(report_id: int, body: FeedbackIn, db: Session = Depends(get_db)):
    r = db.get(Report, report_id)
    if not r:
        raise api_error(404, "not_found", "Report not found.")
    db.add(Feedback(report_id=r.id, name=body.name, rating=body.rating, comment=body.comment))
    db.commit()
    return {"ok": True}


@router.get("/dashboard/stats")
def dashboard_stats(severity: Optional[str] = None, status: Optional[str] = None, city: Optional[str] = None,
                    date_from: Optional[date] = None, date_to: Optional[date] = None, db: Session = Depends(get_db)):
    rows = filtered_query(db, severity, status, city, date_from, date_to).order_by(Report.created_at).all()
    sev = {"Low": 0, "Medium": 0, "High": 0, "Unassessed": 0}
    by_status = {s: 0 for s in STATUSES}
    by_city, by_day = {}, {}
    for r in rows:
        sev[effective_severity(r) or "Unassessed"] += 1
        by_status[r.status] = by_status.get(r.status, 0) + 1
        by_city[r.city.title()] = by_city.get(r.city.title(), 0) + 1
        day = r.created_at.date().isoformat()
        by_day[day] = by_day.get(day, 0) + 1
    recent = sorted(rows, key=lambda r: r.created_at, reverse=True)[:8]
    return {
        "total_reports": len(rows),
        "ai_detected_reports": sum(1 for r in rows if r.detection and r.detection.count > 0),
        "reviewed_by_admin": sum(1 for r in rows if r.reviewed),
        "severity": sev,
        "open_reports": sum(1 for r in rows if r.status not in CLOSED_STATUSES),
        "resolved_reports": sum(1 for r in rows if r.status == "Resolved"),
        "by_status": [{"name": k, "value": v} for k, v in by_status.items()],
        "by_city": sorted([{"name": k, "value": v} for k, v in by_city.items()], key=lambda x: -x["value"])[:10],
        "over_time": [{"date": k, "reports": v} for k, v in sorted(by_day.items())],
        "recent": [summary(r) for r in recent],
        "map_points": [{"id": r.id, "lat": r.latitude, "lng": r.longitude, "severity": effective_severity(r),
                        "road_name": r.road_name} for r in rows if r.latitude is not None],
    }
