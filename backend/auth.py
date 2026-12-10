"""Administrator login and short-lived, revocable sessions for one backend worker."""
import hashlib
import os
import secrets
import time
from collections import deque
from getpass import getpass

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/auth")
sessions: dict[str, float] = {}
student_sessions: dict[str, float] = {}
attempts: deque[float] = deque(maxlen=25)
student_attempts: deque[float] = deque(maxlen=25)

DEMO_STUDENT_USERNAME = "student"
_DEMO_STUDENT_SALT = secrets.token_bytes(16)
_DEMO_STUDENT_DIGEST = hashlib.scrypt(
    b"student123", salt=_DEMO_STUDENT_SALT, n=16384, r=8, p=1
).hex()


def hash_password(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1).hex()


def valid_session(token: str | None) -> bool:
    return sessions.get(token or "", 0) > time.monotonic()


def require_admin(request: Request) -> None:
    if not valid_session(request.cookies.get("lv_admin")):
        raise HTTPException(401, "Sign in to access library administration.")


def valid_student_session(token: str | None) -> bool:
    return student_sessions.get(token or "", 0) > time.monotonic()


def require_student(request: Request) -> str:
    if not valid_student_session(request.cookies.get("lv_student")):
        raise HTTPException(401, "Student demo sign-in required.")
    return DEMO_STUDENT_USERNAME


class StudentCredentials(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class Credentials(BaseModel):
    password: str = Field(min_length=1, max_length=256)


@router.post("/login")
async def login(data: Credentials, response: Response):
    now = time.monotonic()
    while attempts and attempts[0] <= now - 60:
        attempts.popleft()
    if len(attempts) >= 25:
        raise HTTPException(429, "Too many login attempts. Try again in one minute.")
    attempts.append(now)
    stored = os.getenv("ADMIN_PASSWORD_HASH", "")
    try:
        salt, digest = stored.split("$")
        matches = secrets.compare_digest(hash_password(data.password, bytes.fromhex(salt)), digest)
    except ValueError:
        raise HTTPException(503, "Administrator access has not been configured.") from None
    if not matches:
        raise HTTPException(401, "Incorrect password.")
    for key in list(sessions):
        if sessions.get(key, 0) <= now:
            sessions.pop(key, None)
    token = secrets.token_urlsafe(32)
    sessions[token] = now + 3600
    production = os.getenv("APP_ENV") == "production"
    response.set_cookie("lv_admin", token, max_age=3600, httponly=True, secure=production,
                        samesite="none" if production else "lax", path="/")
    return {"authenticated": True}


@router.get("/session", dependencies=[Depends(require_admin)])
def session():
    return {"authenticated": True}


@router.post("/logout")
async def logout(request: Request, response: Response):
    sessions.pop(request.cookies.get("lv_admin", ""), None)
    response.delete_cookie("lv_admin", path="/")
    return {"authenticated": False}


@router.post("/student/login")
async def student_login(data: StudentCredentials, response: Response):
    now = time.monotonic()
    while student_attempts and student_attempts[0] <= now - 60:
        student_attempts.popleft()
    if len(student_attempts) >= 25:
        raise HTTPException(429, "Too many student login attempts. Try again in one minute.")
    student_attempts.append(now)

    uname_ok = secrets.compare_digest(data.username.strip().lower(), DEMO_STUDENT_USERNAME)
    pass_digest = hash_password(data.password, _DEMO_STUDENT_SALT)
    pass_ok = secrets.compare_digest(pass_digest, _DEMO_STUDENT_DIGEST)
    if not (uname_ok and pass_ok):
        raise HTTPException(401, "Invalid demo student username or password.")

    for key in list(student_sessions):
        if student_sessions.get(key, 0) <= now:
            student_sessions.pop(key, None)
    token = secrets.token_urlsafe(32)
    student_sessions[token] = now + 7200
    production = os.getenv("APP_ENV") == "production"
    response.set_cookie(
        "lv_student",
        token,
        max_age=7200,
        httponly=True,
        secure=production,
        samesite="none" if production else "lax",
        path="/",
    )
    return {
        "authenticated": True,
        "username": DEMO_STUDENT_USERNAME,
        "demo": True,
    }


@router.get("/student/session")
def student_session(username: str = Depends(require_student)):
    return {"authenticated": True, "username": username, "demo": True}


@router.post("/student/logout")
async def student_logout(request: Request, response: Response):
    student_sessions.pop(request.cookies.get("lv_student", ""), None)
    response.delete_cookie("lv_student", path="/")
    return {"authenticated": False}


if __name__ == "__main__":
    password = getpass("New administrator password (at least 16 characters): ")
    if len(password) < 16:
        raise SystemExit("Choose a longer password.")
    salt = secrets.token_bytes(16)
    print(salt.hex() + "$" + hash_password(password, salt))
