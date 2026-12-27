"""Accounts: register, log in, log out. The browser keeps the login in a cookie."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from backend import worker
from backend.database import UPLOAD_DIR, get_session
from backend.models import Card, Chat, Document, Grade, Login, User

router = APIRouter(prefix="/auth")
COOKIE = "tutor_login"
DAYS = 30


class Account(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=200)


class UserOut(BaseModel):
    id: int
    username: str


def hash_password(password: str, salt: str) -> str:
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_login(user: User, response: Response, session: Session) -> UserOut:
    token = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(days=DAYS)
    session.add(Login(token_hash=hash_token(token), user_id=user.id, expires=expires))
    session.commit()
    # httponly: scripts on the page cannot read it. samesite: other websites cannot use it.
    response.set_cookie(COOKIE, token, max_age=DAYS * 86400, httponly=True, samesite="strict")
    return UserOut(id=user.id, username=user.username)


def current_user(tutor_login: str | None = Cookie(None), session: Session = Depends(get_session)) -> User:
    """Add this to a route to make it work only for a logged-in user."""
    login = session.get(Login, hash_token(tutor_login)) if tutor_login else None
    if login and login.expires.replace(tzinfo=timezone.utc) > datetime.now(timezone.utc):
        user = session.get(User, login.user_id)
        if user:
            return user
    raise HTTPException(401, "Please log in")


def claim_old_data(user: User, session: Session) -> None:
    """Data saved before accounts existed goes to the first account."""
    seen = set()
    for doc in session.exec(select(Document).where(Document.user_id == None).order_by(Document.created_at)).all():  # noqa: E711
        path = UPLOAD_DIR / f"{doc.id}.pdf"
        if path.exists():
            doc.path = str(path)
            doc.sha = hashlib.sha256(path.read_bytes()).hexdigest()
            if doc.sha in seen:
                continue  # the same PDF was uploaded twice: show it once
            seen.add(doc.sha)
        doc.user_id = user.id
        session.add(doc)
    for table in (Chat, Card, Grade):
        for row in session.exec(select(table).where(table.user_id == None)).all():  # noqa: E711
            row.user_id = user.id
            session.add(row)


@router.post("/register", response_model=UserOut)
def register(body: Account, response: Response, session: Session = Depends(get_session)):
    first = session.exec(select(User)).first() is None
    salt = secrets.token_hex(16)
    user = User(username=body.username.lower(), password=f"{salt}${hash_password(body.password, salt)}")
    session.add(user)
    try:
        session.flush()
    except IntegrityError:
        raise HTTPException(409, "That username is taken")
    if first:
        claim_old_data(user, session)
    result = start_login(user, response, session)
    worker.wake()
    return result


@router.post("/login", response_model=UserOut)
def log_in(body: Account, response: Response, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.username == body.username.lower())).first()
    salt, saved = user.password.split("$") if user else ("00" * 16, "")
    # Always hash, so the time taken does not show whether the username exists
    if not hmac.compare_digest(hash_password(body.password, salt), saved):
        raise HTTPException(401, "Wrong username or password")
    return start_login(user, response, session)


@router.post("/logout")
def log_out(response: Response, tutor_login: str | None = Cookie(None), session: Session = Depends(get_session)):
    login = session.get(Login, hash_token(tutor_login)) if tutor_login else None
    if login:
        session.delete(login)
        session.commit()
    response.delete_cookie(COOKIE)
    return {"ok": True}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return UserOut(id=user.id, username=user.username)
