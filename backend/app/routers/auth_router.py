import re
from fastapi import APIRouter, Header
from pydantic import BaseModel

from ..services.auth_service import (
    register_user,
    login_user,
    get_user_by_token,
    sanitize_user,
    update_profile,
)
from ..services.user_data_service import create_empty_user_csv

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterPayload(BaseModel):
    fullName: str
    email: str
    password: str


class LoginPayload(BaseModel):
    email: str
    password: str


class UpdateProfilePayload(BaseModel):
    fullName: str
    company: str
    role: str


def is_valid_email(email: str):
    email = (email or "").strip()
    pattern = r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    return bool(re.match(pattern, email))


def is_strong_password(password: str):
    password = password or ""

    if len(password) < 8:
        return False, "Password must be at least 8 characters long."

    if not re.search(r"[A-Z]", password):
        return False, "Password must include at least one uppercase letter."

    if not re.search(r"[a-z]", password):
        return False, "Password must include at least one lowercase letter."

    if not re.search(r"\d", password):
        return False, "Password must include at least one number."

    return True, ""


@router.post("/register")
def register(payload: RegisterPayload):
    full_name = (payload.fullName or "").strip()
    email = (payload.email or "").strip()
    password = payload.password or ""

    if not full_name:
        return {
            "status": "error",
            "message": "Full name is required.",
        }

    if not email:
        return {
            "status": "error",
            "message": "Email is required.",
        }

    if not is_valid_email(email):
        return {
            "status": "error",
            "message": "Please enter a valid email address.",
        }

    strong, message = is_strong_password(password)
    if not strong:
        return {
            "status": "error",
            "message": message,
        }

    result = register_user(
        full_name=full_name,
        email=email,
        password=password,
    )

    if result.get("status") == "ok" and result.get("user", {}).get("id"):
        create_empty_user_csv(result["user"]["id"])

    return result


@router.post("/login")
def login(payload: LoginPayload):
    email = (payload.email or "").strip()
    password = payload.password or ""

    if not email or not password:
        return {
            "status": "error",
            "message": "Email and password are required.",
        }

    if not is_valid_email(email):
        return {
            "status": "error",
            "message": "Please enter a valid email address.",
        }

    return login_user(
        email=email,
        password=password,
    )


@router.get("/me")
def me(x_auth_token: str | None = Header(default=None)):
    user = get_user_by_token(x_auth_token)

    if not user:
        return {
            "status": "error",
            "message": "Session expired or user not found.",
        }

    return {
        "status": "ok",
        "user": sanitize_user(user),
    }


@router.post("/profile")
def save_profile(
    payload: UpdateProfilePayload,
    x_auth_token: str | None = Header(default=None),
):
    if not x_auth_token:
        return {
            "status": "error",
            "message": "Missing auth token.",
        }

    full_name = (payload.fullName or "").strip()
    company = (payload.company or "").strip()
    role = (payload.role or "").strip()

    if not full_name:
        return {
            "status": "error",
            "message": "Full name is required.",
        }

    if not role:
        return {
            "status": "error",
            "message": "Role is required.",
        }

    return update_profile(
        token=x_auth_token,
        full_name=full_name,
        company=company,
        role=role,
    )