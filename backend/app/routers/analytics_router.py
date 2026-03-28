from fastapi import APIRouter, Query, Header
import csv
from pathlib import Path
from collections import defaultdict
from datetime import datetime
from dateutil.relativedelta import relativedelta

from ..services.evaluation_service import get_full_evaluation_summary
from ..services.user_data_service import resolve_csv_path_from_token

router = APIRouter(prefix="/analytics", tags=["analytics"])

REQUIRED_COLUMNS = {"date", "revenue", "customer_id", "transaction_id"}


def parse_date(value):
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d")
    except Exception:
        return None


def parse_float(value):
    try:
        if value is None:
            return 0.0
        text = str(value).strip().replace(",", "").replace("$", "")
        if text == "":
            return 0.0
        return float(text)
    except Exception:
        return 0.0


def parse_int(value):
    try:
        if value is None:
            return 0
        text = str(value).strip().replace(",", "")
        if text == "":
            return 0
        return int(float(text))
    except Exception:
        return 0


def clean_text(value):
    if value is None:
        return ""
    return str(value).strip()


def read_csv_rows(csv_path: Path):
    if not csv_path.exists():
        return None, set(), {
            "status": "error",
            "message": f"CSV not found at: {csv_path}",
        }

    with open(csv_path, newline="", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        columns = set(reader.fieldnames or [])

    return rows, columns, None


def get_existing_column(columns, candidates):
    lowered = {c.lower(): c for c in columns}
    for candidate in candidates:
        if candidate.lower() in lowered:
            return lowered[candidate.lower()]
    return None


def compute_window(parsed_rows, dt_from, dt_to):
    total_revenue = 0.0
    customers = set()
    order_ids = set()
    monthly = defaultdict(float)

    for dt, r in parsed_rows:
        if not (dt_from <= dt <= dt_to):
            continue

        revenue = parse_float(r.get("revenue"))
        customer = clean_text(r.get("customer_id"))
        order_id = clean_text(r.get("transaction_id"))

        total_revenue += revenue

        if customer:
            customers.add(customer)
        if order_id:
            order_ids.add(order_id)

        month_key = dt.strftime("%Y-%m")
        monthly[month_key] += revenue

    return total_revenue, len(customers), len(order_ids), monthly


@router.get("/overview")
def overview(
    months: int = Query(12, ge=1, le=36),
    x_auth_token: str | None = Header(default=None),
):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return {
            "status": "error",
            "message": auth_error["message"],
            "available_months": [1],
            "kpis": {
                "total_revenue": 0,
                "sales_growth": 0,
                "active_customers": 0,
                "total_orders": 0,
                "revenue_change": 0,
                "customer_change": 0,
                "order_change": 0,
            },
            "monthly_revenue": [],
        }

    rows, columns, error = read_csv_rows(csv_path)
    if error:
        return {
            "status": "error",
            "message": error["message"],
            "available_months": [1],
            "kpis": {
                "total_revenue": 0,
                "sales_growth": 0,
                "active_customers": 0,
                "total_orders": 0,
                "revenue_change": 0,
                "customer_change": 0,
                "order_change": 0,
            },
            "monthly_revenue": [],
        }

    missing = REQUIRED_COLUMNS - columns
    if missing:
        return {
            "status": "error",
            "message": "Uploaded CSV is missing required columns for analytics.",
            "missing_required_fields": sorted(list(missing)),
            "detected_columns": sorted(list(columns)),
            "available_months": [1],
            "kpis": {
                "total_revenue": 0,
                "sales_growth": 0,
                "active_customers": 0,
                "total_orders": 0,
                "revenue_change": 0,
                "customer_change": 0,
                "order_change": 0,
            },
            "monthly_revenue": [],
        }

    parsed = []
    max_dt = None
    min_dt = None

    for r in rows:
        dt = parse_date(r.get("date"))
        if dt is None:
            continue

        parsed.append((dt, r))

        if max_dt is None or dt > max_dt:
            max_dt = dt
        if min_dt is None or dt < min_dt:
            min_dt = dt

    if not parsed:
        return {
            "status": "error",
            "message": "No valid dated rows found in CSV.",
            "available_months": [1],
            "kpis": {
                "total_revenue": 0,
                "sales_growth": 0,
                "active_customers": 0,
                "total_orders": 0,
                "revenue_change": 0,
                "customer_change": 0,
                "order_change": 0,
            },
            "monthly_revenue": [],
        }

    total_months = (max_dt.year - min_dt.year) * 12 + (max_dt.month - min_dt.month) + 1
    available_months = list(range(1, total_months + 1))
    months = min(months, total_months)

    start_dt = max_dt - relativedelta(months=months) + relativedelta(days=1)
    prev_start = start_dt - relativedelta(months=months)
    prev_end = start_dt - relativedelta(days=1)

    cur_rev, cur_customers, cur_orders, cur_monthly = compute_window(parsed, start_dt, max_dt)
    prev_rev, prev_customers, prev_orders, _ = compute_window(parsed, prev_start, prev_end)

    def pct_change(cur, prev):
        if prev <= 0:
            return 0.0
        return round(((cur - prev) / prev) * 100.0, 2)

    revenue_change = pct_change(cur_rev, prev_rev)
    customer_change = pct_change(cur_customers, prev_customers)
    order_change = pct_change(cur_orders, prev_orders)

    return {
        "status": "ok",
        "filters": {
            "months": months,
            "from": start_dt.strftime("%Y-%m-%d"),
            "to": max_dt.strftime("%Y-%m-%d"),
        },
        "available_months": available_months,
        "kpis": {
            "total_revenue": round(cur_rev, 2),
            "sales_growth": revenue_change,
            "active_customers": cur_customers,
            "total_orders": cur_orders,
            "revenue_change": revenue_change,
            "customer_change": customer_change,
            "order_change": order_change,
        },
        "monthly_revenue": [
            {"month": m, "revenue": round(cur_monthly[m], 2)}
            for m in sorted(cur_monthly.keys())
        ],
    }


@router.get("/top-products")
def top_products(
    limit: int = Query(5, ge=1, le=20),
    x_auth_token: str | None = Header(default=None),
):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return auth_error

    rows, columns, error = read_csv_rows(csv_path)
    if error:
        return error

    product_col = get_existing_column(columns, ["product_id", "product", "sku", "item_id"])
    revenue_col = get_existing_column(columns, ["revenue", "sales", "amount", "total"])
    quantity_col = get_existing_column(columns, ["quantity", "qty", "units"])

    if not product_col or not revenue_col:
        return {
            "status": "error",
            "message": "CSV must contain product and revenue columns for top-products analysis.",
            "detected_columns": sorted(list(columns)),
        }

    grouped = defaultdict(lambda: {"revenue": 0.0, "quantity": 0, "transactions": 0})

    for row in rows:
        product_id = clean_text(row.get(product_col))
        if not product_id:
            continue

        grouped[product_id]["revenue"] += parse_float(row.get(revenue_col))
        grouped[product_id]["transactions"] += 1

        if quantity_col:
            grouped[product_id]["quantity"] += parse_int(row.get(quantity_col))

    ranked = sorted(
        [
            {
                "product_id": product_id,
                "revenue": round(values["revenue"], 2),
                "quantity_sold": int(values["quantity"]),
                "transactions": int(values["transactions"]),
            }
            for product_id, values in grouped.items()
        ],
        key=lambda x: x["revenue"],
        reverse=True,
    )

    return {
        "status": "ok",
        "metric": "revenue",
        "top_products": ranked[:limit],
        "chart_data": [
            {"label": item["product_id"], "value": item["revenue"]}
            for item in ranked[:limit]
        ],
    }


@router.get("/top-profitable-products")
def top_profitable_products(
    limit: int = Query(5, ge=1, le=20),
    x_auth_token: str | None = Header(default=None),
):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return auth_error

    rows, columns, error = read_csv_rows(csv_path)
    if error:
        return error

    product_col = get_existing_column(columns, ["product_id", "product", "sku", "item_id"])
    profit_col = get_existing_column(columns, ["profit_estimate", "profit", "estimated_profit"])
    revenue_col = get_existing_column(columns, ["revenue", "sales", "amount", "total"])

    if not product_col:
        return {
            "status": "error",
            "message": "CSV must contain a product column for profit analysis.",
            "detected_columns": sorted(list(columns)),
        }

    grouped = defaultdict(lambda: {"profit": 0.0, "revenue": 0.0, "transactions": 0})

    for row in rows:
        product_id = clean_text(row.get(product_col))
        if not product_id:
            continue

        grouped[product_id]["transactions"] += 1
        grouped[product_id]["revenue"] += parse_float(row.get(revenue_col)) if revenue_col else 0.0

        if profit_col:
            grouped[product_id]["profit"] += parse_float(row.get(profit_col))
        else:
            revenue = parse_float(row.get(revenue_col)) if revenue_col else 0.0
            grouped[product_id]["profit"] += revenue * 0.30

    ranked = sorted(
        [
            {
                "product_id": product_id,
                "profit_estimate": round(values["profit"], 2),
                "revenue": round(values["revenue"], 2),
                "transactions": int(values["transactions"]),
            }
            for product_id, values in grouped.items()
        ],
        key=lambda x: x["profit_estimate"],
        reverse=True,
    )

    return {
        "status": "ok",
        "metric": "profit_estimate",
        "top_profitable_products": ranked[:limit],
        "chart_data": [
            {"label": item["product_id"], "value": item["profit_estimate"]}
            for item in ranked[:limit]
        ],
    }


@router.get("/sales-by-year")
def sales_by_year(x_auth_token: str | None = Header(default=None)):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return auth_error

    rows, columns, error = read_csv_rows(csv_path)
    if error:
        return error

    date_col = get_existing_column(columns, ["date", "order_date", "purchase_date"])
    revenue_col = get_existing_column(columns, ["revenue", "sales", "amount", "total"])
    customer_col = get_existing_column(columns, ["customer_id", "customer", "user_id"])
    transaction_col = get_existing_column(columns, ["transaction_id", "order_id", "invoice_id"])

    if not date_col or not revenue_col:
        return {
            "status": "error",
            "message": "CSV must contain date and revenue columns for yearly sales analysis.",
            "detected_columns": sorted(list(columns)),
        }

    yearly = defaultdict(lambda: {"revenue": 0.0, "orders": 0, "customers": set()})

    for row in rows:
        dt = parse_date(row.get(date_col))
        if dt is None:
            continue

        year = dt.year
        yearly[year]["revenue"] += parse_float(row.get(revenue_col))

        if transaction_col and clean_text(row.get(transaction_col)):
            yearly[year]["orders"] += 1

        if customer_col:
            customer_id = clean_text(row.get(customer_col))
            if customer_id:
                yearly[year]["customers"].add(customer_id)

    output = []
    for year in sorted(yearly.keys()):
        output.append(
            {
                "year": year,
                "revenue": round(yearly[year]["revenue"], 2),
                "orders": int(yearly[year]["orders"]),
                "active_customers": len(yearly[year]["customers"]),
            }
        )

    return {
        "status": "ok",
        "sales_by_year": output,
        "chart_data": [
            {"label": str(item["year"]), "value": item["revenue"]}
            for item in output
        ],
    }


@router.get("/revenue-by-category")
def revenue_by_category(
    limit: int = Query(10, ge=1, le=50),
    x_auth_token: str | None = Header(default=None),
):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return auth_error

    rows, columns, error = read_csv_rows(csv_path)
    if error:
        return error

    category_col = get_existing_column(columns, ["category", "product_category"])
    revenue_col = get_existing_column(columns, ["revenue", "sales", "amount", "total"])

    if not category_col or not revenue_col:
        return {
            "status": "error",
            "message": "CSV must contain category and revenue columns.",
            "detected_columns": sorted(list(columns)),
        }

    grouped = defaultdict(float)

    for row in rows:
        category = clean_text(row.get(category_col))
        if not category:
            continue

        grouped[category] += parse_float(row.get(revenue_col))

    ranked = sorted(
        [{"category": k, "revenue": round(v, 2)} for k, v in grouped.items()],
        key=lambda x: x["revenue"],
        reverse=True,
    )

    return {
        "status": "ok",
        "metric": "revenue",
        "categories": ranked[:limit],
        "chart_data": [
            {"label": item["category"], "value": item["revenue"]}
            for item in ranked[:limit]
        ],
    }


@router.get("/profit-by-category")
def profit_by_category(
    limit: int = Query(10, ge=1, le=50),
    x_auth_token: str | None = Header(default=None),
):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return auth_error

    rows, columns, error = read_csv_rows(csv_path)
    if error:
        return error

    category_col = get_existing_column(columns, ["category", "product_category"])
    profit_col = get_existing_column(columns, ["profit_estimate", "profit"])
    revenue_col = get_existing_column(columns, ["revenue", "sales", "amount"])

    if not category_col:
        return {
            "status": "error",
            "message": "CSV must contain category column.",
            "detected_columns": sorted(list(columns)),
        }

    grouped = defaultdict(float)

    for row in rows:
        category = clean_text(row.get(category_col))
        if not category:
            continue

        if profit_col:
            grouped[category] += parse_float(row.get(profit_col))
        else:
            grouped[category] += parse_float(row.get(revenue_col)) * 0.30

    ranked = sorted(
        [{"category": k, "profit": round(v, 2)} for k, v in grouped.items()],
        key=lambda x: x["profit"],
        reverse=True,
    )

    return {
        "status": "ok",
        "metric": "profit",
        "categories": ranked[:limit],
        "chart_data": [
            {"label": item["category"], "value": item["profit"]}
            for item in ranked[:limit]
        ],
    }


@router.get("/evaluation")
def evaluation(x_auth_token: str | None = Header(default=None)):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return auth_error

    return get_full_evaluation_summary(csv_path=csv_path, token=x_auth_token)