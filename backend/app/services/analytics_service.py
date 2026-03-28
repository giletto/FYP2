import csv
from pathlib import Path
from datetime import datetime
from collections import defaultdict

DATA_PATH = Path(__file__).resolve().parents[3] / "ml" / "data" / "transactions.csv"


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


def read_rows():
    if not DATA_PATH.exists():
        return []

    with open(DATA_PATH, newline="", encoding="utf-8-sig", errors="replace") as f:
        return list(csv.DictReader(f))


def get_existing_column(columns, candidates):
    lowered = {c.lower(): c for c in columns}
    for candidate in candidates:
        if candidate.lower() in lowered:
            return lowered[candidate.lower()]
    return None


def get_sales_by_year():
    rows = read_rows()
    if not rows:
        return {
            "status": "error",
            "summary": "I couldn't access any transaction data.",
            "chart_data": [],
            "sales_by_year": [],
        }

    columns = set(rows[0].keys()) if rows else set()

    date_col = get_existing_column(columns, ["date", "order_date", "purchase_date"])
    revenue_col = get_existing_column(columns, ["revenue", "sales", "amount", "total"])
    customer_col = get_existing_column(columns, ["customer_id", "customer", "user_id"])
    transaction_col = get_existing_column(columns, ["transaction_id", "order_id", "invoice_id"])

    if not date_col or not revenue_col:
        return {
            "status": "error",
            "summary": "The dataset needs date and revenue columns for yearly sales analysis.",
            "chart_data": [],
            "sales_by_year": [],
        }

    grouped = defaultdict(lambda: {"revenue": 0.0, "orders": 0, "customers": set()})

    for row in rows:
        dt = parse_date(row.get(date_col))
        if not dt:
            continue

        year = dt.year
        grouped[year]["revenue"] += parse_float(row.get(revenue_col))

        if transaction_col and clean_text(row.get(transaction_col)):
            grouped[year]["orders"] += 1

        if customer_col:
            customer_id = clean_text(row.get(customer_col))
            if customer_id:
                grouped[year]["customers"].add(customer_id)

    sales_by_year = []
    for year in sorted(grouped.keys()):
        sales_by_year.append(
            {
                "year": year,
                "revenue": round(grouped[year]["revenue"], 2),
                "orders": grouped[year]["orders"],
                "active_customers": len(grouped[year]["customers"]),
            }
        )

    if not sales_by_year:
        return {
            "status": "error",
            "summary": "I couldn't build sales by year from the dataset.",
            "chart_data": [],
            "sales_by_year": [],
        }

    latest = sales_by_year[-1]

    return {
        "status": "ok",
        "summary": (
            f"Your latest yearly sales record is {latest['year']} with "
            f"${latest['revenue']:,.2f} in revenue, {latest['orders']} orders, "
            f"and {latest['active_customers']} active customers."
        ),
        "chart_data": [
            {"label": str(item["year"]), "value": item["revenue"]}
            for item in sales_by_year
        ],
        "sales_by_year": sales_by_year,
    }


def get_profit_by_year():
    rows = read_rows()
    if not rows:
        return {
            "status": "error",
            "summary": "I couldn't access any transaction data.",
            "chart_data": [],
            "profit_by_year": [],
        }

    columns = set(rows[0].keys()) if rows else set()

    date_col = get_existing_column(columns, ["date", "order_date", "purchase_date"])
    revenue_col = get_existing_column(columns, ["revenue", "sales", "amount", "total"])
    profit_col = get_existing_column(columns, ["profit_estimate", "profit", "estimated_profit"])

    if not date_col:
        return {
            "status": "error",
            "summary": "The dataset needs a date column for yearly profit analysis.",
            "chart_data": [],
            "profit_by_year": [],
        }

    grouped = defaultdict(float)

    for row in rows:
        dt = parse_date(row.get(date_col))
        if not dt:
            continue

        year = dt.year

        if profit_col:
            profit_value = parse_float(row.get(profit_col))
        else:
            profit_value = parse_float(row.get(revenue_col)) * 0.30 if revenue_col else 0.0

        grouped[year] += profit_value

    profit_by_year = [
        {"year": year, "profit": round(value, 2)}
        for year, value in sorted(grouped.items(), key=lambda x: x[0])
    ]

    if not profit_by_year:
        return {
            "status": "error",
            "summary": "I couldn't build profit by year from the dataset.",
            "chart_data": [],
            "profit_by_year": [],
        }

    latest = profit_by_year[-1]

    return {
        "status": "ok",
        "summary": (
            f"Your latest yearly profit record is {latest['year']} with "
            f"estimated profit of ${latest['profit']:,.2f}."
        ),
        "chart_data": [
            {"label": str(item["year"]), "value": item["profit"]}
            for item in profit_by_year
        ],
        "profit_by_year": profit_by_year,
    }


def get_top_products(limit=5):
    rows = read_rows()
    if not rows:
        return {
            "status": "error",
            "summary": "I couldn't access any transaction data.",
            "chart_data": [],
            "top_products": [],
        }

    columns = set(rows[0].keys()) if rows else set()

    product_col = get_existing_column(columns, ["product_id", "product", "sku", "item_id"])
    revenue_col = get_existing_column(columns, ["revenue", "sales", "amount", "total"])
    quantity_col = get_existing_column(columns, ["quantity", "qty", "units"])

    if not product_col or not revenue_col:
        return {
            "status": "error",
            "summary": "The dataset needs product and revenue columns for top product analysis.",
            "chart_data": [],
            "top_products": [],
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
    )[:limit]

    if not ranked:
        return {
            "status": "error",
            "summary": "I couldn't build top products from the dataset.",
            "chart_data": [],
            "top_products": [],
        }

    return {
        "status": "ok",
        "summary": (
            f"Your top product is {ranked[0]['product_id']} with "
            f"${ranked[0]['revenue']:,.2f} in revenue."
        ),
        "chart_data": [
            {"label": item["product_id"], "value": item["revenue"]}
            for item in ranked
        ],
        "top_products": ranked,
    }