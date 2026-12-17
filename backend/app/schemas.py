from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class ComplaintIn(BaseModel):
    text: str = Field(min_length=3, max_length=3000)


class StatusIn(BaseModel):
    status: str
    notes: Optional[str] = Field(default=None, max_length=2000)


class ReviewIn(BaseModel):
    severity: Optional[str] = None   # Low | Medium | High
    priority: Optional[str] = None   # Low | Medium | High | Critical
    notes: Optional[str] = Field(default=None, max_length=2000)
    reviewed: Optional[bool] = None


class FeedbackIn(BaseModel):
    name: Optional[str] = Field(default=None, max_length=120)
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=1000)
