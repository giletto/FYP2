import csv
import json
from pathlib import Path

from ..services.auth_service import get_user_by_token

BASE_DIR = Path(__file__).resolve().parents[3]
DATA_ROOT = BASE_DIR / "ml" / "data"
USER_DATA_ROOT = DATA_ROOT / "user_data"
DEFAULT_SHARED_CSV_PATH = DATA_ROOT / "transactions.csv"

DEFAULT_HEADERS = [
    "date",
    "revenue",
    "customer_id",
    "transaction_id",
    "product_id",
    "category",
    "quantity",
    "profit",
    "profit_estimate",
]


def get_user_data_dir(user_id: str):
    return USER_DATA_ROOT / str(user_id)


def get_user_csv_path(user_id: str):
    return get_user_data_dir(user_id) / "transactions.csv"


def get_user_sus_path(user_id: str):
    return get_user_data_dir(user_id) / "sus_results.json"


def ensure_user_data_dir(user_id: str):
    user_dir = get_user_data_dir(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir


def create_empty_user_csv(user_id: str):
    ensure_user_data_dir(user_id)

    csv_path = get_user_csv_path(user_id)
    if not csv_path.exists():
      with open(csv_path, "w", newline="", encoding="utf-8") as f:
          writer = csv.DictWriter(f, fieldnames=DEFAULT_HEADERS)
          writer.writeheader()

    return csv_path


def create_empty_user_sus_file(user_id: str):
    ensure_user_data_dir(user_id)

    sus_path = get_user_sus_path(user_id)
    if not sus_path.exists():
        with open(sus_path, "w", encoding="utf-8") as f:
            json.dump({"results": []}, f, indent=2)

    return sus_path


def get_user_from_token(token: str):
    if not token:
        return None, {
            "status": "error",
            "message": "Missing auth token.",
        }

    user = get_user_by_token(token)
    if not user:
        return None, {
            "status": "error",
            "message": "Invalid session or user not found.",
        }

    return user, None


def get_user_and_csv_path_from_token(token: str):
    user, error = get_user_from_token(token)
    if error:
        return None, None, error

    csv_path = create_empty_user_csv(user["id"])
    return user, csv_path, None


def get_user_and_sus_path_from_token(token: str):
    user, error = get_user_from_token(token)
    if error:
        return None, None, error

    sus_path = create_empty_user_sus_file(user["id"])
    return user, sus_path, None


def resolve_csv_path_from_token(token: str, allow_shared_fallback: bool = False):
    if not token:
        if allow_shared_fallback:
            return DEFAULT_SHARED_CSV_PATH, None
        return None, {
            "status": "error",
            "message": "Missing auth token.",
        }

    user = get_user_by_token(token)
    if not user:
        if allow_shared_fallback:
            return DEFAULT_SHARED_CSV_PATH, None
        return None, {
            "status": "error",
            "message": "Invalid session or user not found.",
        }

    return create_empty_user_csv(user["id"]), None