from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_token, hash_password, verify_password
from app.database.db import get_db
from app.database.models import User
from app.schemas import RegisterIn
from app.services.storage import api_error

router = APIRouter(prefix="/api/auth", tags=["auth"])


def user_out(u: User) -> dict:
    return {"id": u.id, "name": u.name, "email": u.email, "role": u.role}


@router.post("/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise api_error(409, "email_taken", "An account with this email already exists.")
    u = User(name=body.name.strip(), email=email, hashed_password=hash_password(body.password), role="user")
    db.add(u)
    db.commit()
    return {"access_token": create_token(u.id, u.role), "token_type": "bearer", "user": user_out(u)}


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    u = db.query(User).filter(User.email == form.username.lower()).first()
    if not u or not verify_password(form.password, u.hashed_password):
        raise api_error(401, "bad_credentials", "Incorrect email or password.")
    return {"access_token": create_token(u.id, u.role), "token_type": "bearer", "user": user_out(u)}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_out(user)
