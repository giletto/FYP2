from fastapi import APIRouter, File, UploadFile, Header
from datetime import datetime
import csv
import io

from ..services.user_data_service import get_user_and_csv_path_from_token

router = APIRouter(prefix="/upload", tags=["upload"])

REQUIRED_COLUMNS = ["date", "revenue", "customer_id", "transaction_id"]
IMPORTANT_OPTIONAL_COLUMNS = ["product_id", "category", "quantity", "profit", "profit_estimate"]


def clean_text(value):
    if value is None:
        return ""
    return str(value).strip()


def parse_date(value):
    text = clean_text(value)
    if not text:
        return None

    formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d-%m-%Y",
        "%Y/%m/%d",
        "%d %b %Y",
        "%d %B %Y",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(text, fmt)
        except Exception:
            continue

    return None


def parse_float(value):
    text = clean_text(value).replace(",", "").replace("$", "")
    if not text:
        return None
    try:
        return float(text)
    except Exception:
        return None


def parse_int(value):
    text = clean_text(value).replace(",", "")
    if not text:
        return None
    try:
        return int(float(text))
    except Exception:
        return None


def normalize_columns(fieldnames):
    if not fieldnames:
        return []

    normalized = []
    seen = set()

    for name in fieldnames:
        cleaned = clean_text(name)
        lowered = cleaned.lower()

        if not lowered:
            continue

        if lowered in seen:
            continue

        seen.add(lowered)
        normalized.append(lowered)

    return normalized


def build_clean_row(raw_row, normalized_columns):
    row = {}
    for col in normalized_columns:
        row[col] = clean_text(raw_row.get(col))
    return row


@router.post("/csv")
async def upload_csv(
    file: UploadFile = File(...),
    x_auth_token: str | None = Header(default=None),
):
    user, data_path, auth_error = get_user_and_csv_path_from_token(x_auth_token)
    if auth_error:
        return auth_error

    if not file.filename or not file.filename.lower().endswith(".csv"):
        return {
            "status": "error",
            "message": "Only CSV files are allowed.",
        }

    previous_dataset_exists = data_path.exists() and data_path.stat().st_size > 0

    try:
        raw_bytes = await file.read()
        decoded = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return {
            "status": "error",
            "message": "The CSV file could not be decoded as UTF-8.",
        }

    reader = csv.DictReader(io.StringIO(decoded))
    original_fieldnames = reader.fieldnames or []
    normalized_columns = normalize_columns(original_fieldnames)

    if not normalized_columns:
        return {
            "status": "error",
            "message": "The uploaded CSV does not contain valid column headers.",
        }

    missing_required = [col for col in REQUIRED_COLUMNS if col not in normalized_columns]
    if missing_required:
        return {
            "status": "error",
            "message": "Upload rejected because required columns are missing.",
            "missing_required_columns": missing_required,
            "detected_columns": normalized_columns,
            "dataset_replaced": False,
        }

    rows = []
    for raw_row in reader:
        lowered_row = {}
        for key, value in raw_row.items():
            lowered_row[clean_text(key).lower()] = value
        rows.append(build_clean_row(lowered_row, normalized_columns))

    if not rows:
        return {
            "status": "error",
            "message": "The uploaded CSV has no data rows.",
            "dataset_replaced": False,
        }

    validation = {
        "total_rows_read": len(rows),
        "saved_rows": 0,
        "dropped_rows": 0,
        "invalid_date_rows": 0,
        "missing_date_rows": 0,
        "missing_revenue_rows": 0,
        "invalid_revenue_rows": 0,
        "missing_customer_id_rows": 0,
        "missing_transaction_id_rows": 0,
        "duplicate_transaction_id_rows": 0,
        "missing_product_id_rows": 0,
        "negative_revenue_rows": 0,
        "warnings": [],
    }

    seen_transaction_ids = set()
    cleaned_rows = []

    for row in rows:
        date_raw = row.get("date", "")
        revenue_raw = row.get("revenue", "")
        customer_id = clean_text(row.get("customer_id", ""))
        transaction_id = clean_text(row.get("transaction_id", ""))
        product_id = clean_text(row.get("product_id", "")) if "product_id" in normalized_columns else ""

        parsed_date = parse_date(date_raw)
        parsed_revenue = parse_float(revenue_raw)

        drop_row = False

        if not clean_text(date_raw):
            validation["missing_date_rows"] += 1
            drop_row = True
        elif parsed_date is None:
            validation["invalid_date_rows"] += 1
            drop_row = True

        if not clean_text(revenue_raw):
            validation["missing_revenue_rows"] += 1
            drop_row = True
        elif parsed_revenue is None:
            validation["invalid_revenue_rows"] += 1
            drop_row = True

        if parsed_revenue is not None and parsed_revenue < 0:
            validation["negative_revenue_rows"] += 1

        if not customer_id:
            validation["missing_customer_id_rows"] += 1
            drop_row = True

        if not transaction_id:
            validation["missing_transaction_id_rows"] += 1
            drop_row = True
        elif transaction_id in seen_transaction_ids:
            validation["duplicate_transaction_id_rows"] += 1
            drop_row = True

        if "product_id" in normalized_columns and not product_id:
            validation["missing_product_id_rows"] += 1

        if drop_row:
            validation["dropped_rows"] += 1
            continue

        seen_transaction_ids.add(transaction_id)

        cleaned_row = {}
        for col in normalized_columns:
            value = clean_text(row.get(col, ""))

            if col == "date":
                cleaned_row[col] = parsed_date.strftime("%Y-%m-%d")
            elif col == "revenue":
                cleaned_row[col] = f"{parsed_revenue:.2f}"
            elif col == "quantity":
                parsed_qty = parse_int(value)
                cleaned_row[col] = str(parsed_qty if parsed_qty is not None else 0)
            elif col in {"profit", "profit_estimate"}:
                parsed_profit = parse_float(value)
                cleaned_row[col] = f"{parsed_profit:.2f}" if parsed_profit is not None else ""
            else:
                cleaned_row[col] = value

        cleaned_rows.append(cleaned_row)

    validation["saved_rows"] = len(cleaned_rows)

    if validation["saved_rows"] == 0:
        return {
            "status": "error",
            "message": "Upload rejected because no valid rows remained after validation.",
            "dataset_replaced": False,
            "validation": validation,
        }

    if validation["invalid_date_rows"] > 0:
        validation["warnings"].append(
            f"{validation['invalid_date_rows']} row(s) had invalid dates and were removed."
        )
    if validation["missing_date_rows"] > 0:
        validation["warnings"].append(
            f"{validation['missing_date_rows']} row(s) had missing dates and were removed."
        )
    if validation["missing_revenue_rows"] > 0:
        validation["warnings"].append(
            f"{validation['missing_revenue_rows']} row(s) had missing revenue and were removed."
        )
    if validation["invalid_revenue_rows"] > 0:
        validation["warnings"].append(
            f"{validation['invalid_revenue_rows']} row(s) had invalid revenue and were removed."
        )
    if validation["missing_customer_id_rows"] > 0:
        validation["warnings"].append(
            f"{validation['missing_customer_id_rows']} row(s) had missing customer IDs and were removed."
        )
    if validation["missing_transaction_id_rows"] > 0:
        validation["warnings"].append(
            f"{validation['missing_transaction_id_rows']} row(s) had missing transaction IDs and were removed."
        )
    if validation["duplicate_transaction_id_rows"] > 0:
        validation["warnings"].append(
            f"{validation['duplicate_transaction_id_rows']} duplicate transaction ID row(s) were removed."
        )
    if validation["missing_product_id_rows"] > 0:
        validation["warnings"].append(
            f"{validation['missing_product_id_rows']} row(s) have missing product IDs."
        )
    if validation["negative_revenue_rows"] > 0:
        validation["warnings"].append(
            f"{validation['negative_revenue_rows']} row(s) contain negative revenue values."
        )

    data_path.parent.mkdir(parents=True, exist_ok=True)

    with open(data_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=normalized_columns)
        writer.writeheader()
        writer.writerows(cleaned_rows)

    return {
        "status": "ok",
        "message": "CSV uploaded, validated, and cleaned successfully.",
        "dataset_replaced": True,
        "previous_dataset_existed": previous_dataset_exists,
        "detected_columns": normalized_columns,
        "validation": validation,
        "user_id": user["id"],
    }