from pathlib import Path
import pandas as pd
import math

DEFAULT_DATA_PATH = Path(__file__).resolve().parents[3] / "ml" / "data" / "transactions.csv"


def load_inventory_data(csv_path: Path | None = None):
    data_path = csv_path or DEFAULT_DATA_PATH

    if not data_path.exists():
        return None

    return pd.read_csv(data_path, encoding="utf-8-sig")


def recommend_inventory(product_id: str, csv_path: Path | None = None):
    df = load_inventory_data(csv_path)

    if df is None:
        return {
            "status": "error",
            "message": "No user dataset found. Please upload a CSV first."
        }

    required = {"product_id", "date"}
    missing = required - set(df.columns)
    if missing:
        return {
            "status": "error",
            "message": f"Missing required columns: {sorted(list(missing))}"
        }

    working = df.copy()
    working["product_id"] = working["product_id"].astype(str).str.strip()
    working["date"] = pd.to_datetime(working["date"], errors="coerce")

    if "quantity" in working.columns:
        working["quantity"] = pd.to_numeric(working["quantity"], errors="coerce").fillna(1)
    else:
        working["quantity"] = 1

    working = working.dropna(subset=["date"])
    product_df = working[working["product_id"] == str(product_id).strip()].copy()

    if product_df.empty:
        return {
            "status": "error",
            "message": f"Product '{product_id}' not found"
        }

    daily = (
        product_df.groupby(product_df["date"].dt.strftime("%Y-%m-%d"))["quantity"]
        .sum()
        .reset_index(name="daily_demand")
    )

    if daily.empty:
        return {
            "status": "error",
            "message": f"No valid demand records found for product '{product_id}'."
        }

    avg_daily_demand = float(daily["daily_demand"].mean())
    std_daily_demand = float(daily["daily_demand"].std(ddof=0) if len(daily) > 1 else 0.0)

    annual_demand = max(avg_daily_demand * 365, 1.0)
    ordering_cost = 50.0
    holding_cost = 5.0
    lead_time_days = 7.0
    z_score = 1.65

    eoq = math.sqrt((2 * annual_demand * ordering_cost) / holding_cost)
    safety_stock = z_score * std_daily_demand * math.sqrt(lead_time_days)
    reorder_point = (avg_daily_demand * lead_time_days) + safety_stock

    return {
        "status": "ok",
        "product_id": str(product_id),
        "avg_daily_demand": round(avg_daily_demand, 2),
        "std_daily_demand": round(std_daily_demand, 2),
        "EOQ": round(eoq, 2),
        "safety_stock": round(safety_stock, 2),
        "reorder_point": round(reorder_point, 2),
    }