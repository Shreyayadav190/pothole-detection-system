from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.db import Base


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


STATUSES = ["Submitted", "Under Review", "Scheduled", "In Progress", "Resolved", "Rejected"]
CLOSED_STATUSES = ["Resolved", "Rejected"]


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="user", nullable=False)  # "user" | "admin"
    created_at = Column(DateTime, default=utcnow)


class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True)
    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reporter_name = Column(String(120), nullable=True)
    contact = Column(String(255), nullable=True)  # private: shown to admins only
    road_name = Column(String(255), nullable=False)
    city = Column(String(120), nullable=False, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    image_path = Column(String(255), nullable=True)
    annotated_path = Column(String(255), nullable=True)
    description = Column(Text, nullable=False)
    road_condition = Column(String(40), default="unknown")
    status = Column(String(20), default="Submitted", index=True)
    created_at = Column(DateTime, default=utcnow, index=True)
    # Admin review fields
    admin_severity = Column(String(10), nullable=True)   # overrides the AI estimate
    admin_priority = Column(String(10), nullable=True)   # Low | Medium | High | Critical
    admin_notes = Column(Text, nullable=True)
    reviewed = Column(Boolean, default=False)
    priority_score = Column(Float, default=0)
    priority_breakdown = Column(JSON, nullable=True)

    detection = relationship("Detection", uselist=False, back_populates="report", cascade="all, delete-orphan")
    analysis = relationship("ComplaintAnalysis", uselist=False, back_populates="report", cascade="all, delete-orphan")
    recommendation = relationship("RepairRecommendation", uselist=False, back_populates="report", cascade="all, delete-orphan")
    history = relationship("RepairHistory", back_populates="report", cascade="all, delete-orphan", order_by="RepairHistory.id")
    feedback = relationship("Feedback", back_populates="report", cascade="all, delete-orphan")


class Detection(Base):
    __tablename__ = "detections"
    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey("reports.id"), unique=True, nullable=False)
    model_version = Column(String(120))
    count = Column(Integer, default=0)
    boxes = Column(JSON, default=list)  # [{x1,y1,x2,y2,confidence,label}]
    mean_confidence = Column(Float, nullable=True)
    severity = Column(String(10), nullable=True)  # estimated visual severity
    severity_explanation = Column(Text, nullable=True)
    image_width = Column(Integer)
    image_height = Column(Integer)
    inferred_at = Column(DateTime, default=utcnow)
    report = relationship("Report", back_populates="detection")


class ComplaintAnalysis(Base):
    __tablename__ = "complaint_analyses"
    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey("reports.id"), unique=True, nullable=False)
    sentiment = Column(String(20))
    sentiment_score = Column(Float, nullable=True)
    urgency = Column(String(20))
    risk_indicators = Column(JSON, default=list)
    explanation = Column(Text)
    model_version = Column(String(160))
    report = relationship("Report", back_populates="analysis")


class RepairRecommendation(Base):
    __tablename__ = "repair_recommendations"
    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey("reports.id"), unique=True, nullable=False)
    suggested_action = Column(Text)
    rationale = Column(Text)
    review_status = Column(String(40), default="Pending engineer review")
    report = relationship("Report", back_populates="recommendation")


class RepairHistory(Base):
    __tablename__ = "repair_history"
    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False)
    previous_status = Column(String(20), nullable=True)
    new_status = Column(String(20))
    notes = Column(Text, nullable=True)
    updated_by = Column(String(120), nullable=True)
    timestamp = Column(DateTime, default=utcnow)
    report = relationship("Report", back_populates="history")


class Feedback(Base):
    __tablename__ = "feedback"
    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False)
    name = Column(String(120), nullable=True)
    rating = Column(Integer)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    report = relationship("Report", back_populates="feedback")
