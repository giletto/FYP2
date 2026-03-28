import json
import hashlib
import secrets
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "ml" / "data"
USERS_PATH = DATA_DIR / "users.json"

DEFAULT_PROFILE = {
    "company": "",
    "role": "Business Owner",
}


def ensure_data_store():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not USERS_PATH.exists():
        with open(USERS_PATH, "w", encoding="utf-8") as f:
            json.dump({"users": []}, f, indent=2)


def load_users():
    ensure_data_store()
    try:
        with open(USERS_PATH, "r", encoding="utf-8") as f:
            payload = json.load(f)
            if not isinstance(payload, dict):
                return {"users": []}
            if "users" not in payload or not isinstance(payload["users"], list):
                payload["users"] = []
            return payload
    except Exception:
        return {"users": []}


def save_users(payload):
    ensure_data_store()
    with open(USERS_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def hash_password(password: str):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def normalize_email(email: str):
    return (email or "").strip().lower()


def generate_token():
    return secrets.token_hex(24)


def get_user_by_email(email: str):
    email = normalize_email(email)
    payload = load_users()
    for user in payload["users"]:
        if normalize_email(user.get("email")) == email:
            return user
    return None


def get_user_by_token(token: str):
    if not token:
        return None

    payload = load_users()
    for user in payload["users"]:
        if user.get("token") == token:
            return user
    return None


def sanitize_user(user: dict):
    if not user:
        return None

    return {
        "id": user.get("id"),
        "fullName": user.get("fullName"),
        "email": user.get("email"),
        "company": user.get("company", ""),
        "role": user.get("role", "Business Owner"),
        "createdAt": user.get("createdAt"),
    }


def register_user(full_name: str, email: str, password: str):
    payload = load_users()
    email = normalize_email(email)

    if get_user_by_email(email):
        return {
            "status": "error",
            "message": "An account with this email already exists.",
        }

    token = generate_token()
    user_id = secrets.token_hex(8)

    new_user = {
        "id": user_id,
        "fullName": (full_name or "").strip(),
        "email": email,
        "passwordHash": hash_password(password),
        "company": DEFAULT_PROFILE["company"],
        "role": DEFAULT_PROFILE["role"],
        "token": token,
        "createdAt": datetime.now().isoformat(),
    }

    payload["users"].append(new_user)
    save_users(payload)

    return {
        "status": "ok",
        "message": "Account created successfully.",
        "token": token,
        "user": sanitize_user(new_user),
    }


def login_user(email: str, password: str):
    payload = load_users()
    email = normalize_email(email)
    password_hash = hash_password(password)

    for user in payload["users"]:
        if (
            normalize_email(user.get("email")) == email
            and user.get("passwordHash") == password_hash
        ):
            user["token"] = generate_token()
            save_users(payload)

            return {
                "status": "ok",
                "message": "Login successful.",
                "token": user["token"],
                "user": sanitize_user(user),
            }

    return {
        "status": "error",
        "message": "Invalid email or password.",
    }


def update_profile(token: str, full_name: str, company: str, role: str):
    payload = load_users()

    for user in payload["users"]:
        if user.get("token") == token:
            user["fullName"] = (full_name or "").strip()
            user["company"] = (company or "").strip()
            user["role"] = (role or "Business Owner").strip()
            save_users(payload)

            return {
                "status": "ok",
                "message": "Profile updated successfully.",
                "user": sanitize_user(user),
            }

    return {
        "status": "error",
        "message": "User not found or session expired.",
    }