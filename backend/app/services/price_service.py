from pathlib import Path
import pandas as pd

DEFAULT_DATA_PATH = Path(__file__).resolve().parents[3] / "ml" / "data" / "transactions.csv"


def get_data(csv_path: Path | None = None):
    data_path = csv_path or DEFAULT_DATA_PATH

    if not data_path.exists():
        return None

    return pd.read_csv(data_path, encoding="utf-8-sig")


def recommend_price(product_id: str, csv_path: Path | None = None):
    df = get_data(csv_path)

    if df is None:
        return {
            "status": "no_data",
            "message": "No user dataset found. Please upload a CSV first."
        }

    required_cols = {"product_id", "revenue"}
    missing = required_cols - set(df.columns)
    if missing:
        return {
            "status": "error",
            "message": f"Missing required columns: {sorted(list(missing))}"
        }

    working = df.copy()

    working["product_id"] = working["product_id"].astype(str).str.strip()
    working["revenue"] = pd.to_numeric(working["revenue"], errors="coerce")

    if "quantity" in working.columns:
        working["quantity"] = pd.to_numeric(working["quantity"], errors="coerce")
    else:
        working["quantity"] = 1

    if "unit_price" in working.columns:
        working["unit_price"] = pd.to_numeric(working["unit_price"], errors="coerce")
    else:
        working["unit_price"] = working["revenue"] / working["quantity"].replace(0, pd.NA)

    working = working.dropna(subset=["product_id", "revenue", "quantity", "unit_price"])

    product_df = working[working["product_id"] == str(product_id).strip()]

    if product_df.empty:
        return {
            "status": "error",
            "message": f"Product '{product_id}' not found"
        }

    total_quantity = float(product_df["quantity"].sum())
    total_revenue = float(product_df["revenue"].sum())
    avg_price = float(product_df["unit_price"].mean())
    avg_quantity = float(product_df["quantity"].mean())
    transaction_count = int(len(product_df))

    if avg_quantity >= 5:
        uplift = 0.08
        reason = "High demand detected from average quantity sold"
    elif avg_quantity >= 3:
        uplift = 0.05
        reason = "Moderate demand detected from sales history"
    else:
        uplift = -0.03
        reason = "Lower demand detected, slight price reduction suggested"

    recommended_price = avg_price * (1 + uplift)
    expected_revenue_change = uplift * 100

    return {
        "status": "ok",
        "product_id": str(product_id),
        "transaction_count": transaction_count,
        "avg_unit_price": round(avg_price, 2),
        "avg_quantity_sold": round(avg_quantity, 2),
        "total_quantity_sold": round(total_quantity, 2),
        "total_revenue": round(total_revenue, 2),
        "recommended_price": round(recommended_price, 2),
        "expected_change_percent": round(expected_revenue_change, 2),
        "reason": reason,
    }