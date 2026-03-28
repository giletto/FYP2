import pandas as pd
from prophet import Prophet
from pathlib import Path
import csv
from datetime import datetime
from collections import defaultdict

DEFAULT_DATA_PATH = Path(__file__).resolve().parents[3] / "ml" / "data" / "transactions.csv"


def parse_date(value):
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d")
    except Exception:
        return None


def parse_float(value):
    try:
        return float(str(value).replace(",", "").replace("$", "").strip())
    except Exception:
        return 0.0


def load_daily_revenue(csv_path: Path | None = None):
    data_path = csv_path or DEFAULT_DATA_PATH

    if not data_path.exists():
        return []

    daily = defaultdict(float)

    with open(data_path, newline="", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.DictReader(f)

        for row in reader:
            dt = parse_date(row.get("date"))
            if not dt:
                continue

            revenue = parse_float(row.get("revenue"))
            daily[dt.strftime("%Y-%m-%d")] += revenue

    return [{"ds": k, "y": v} for k, v in sorted(daily.items())]


def generate_forecast(days=7, csv_path: Path | None = None):
    rows = load_daily_revenue(csv_path)

    if not rows:
        return {
            "status": "error",
            "message": "No historical data available for forecasting."
        }

    df = pd.DataFrame(rows)
    df["ds"] = pd.to_datetime(df["ds"])
    df["y"] = df["y"].astype(float)

    if len(df) < 2:
        return {
            "status": "error",
            "message": "Not enough historical data available for forecasting."
        }

    model = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=True,
        daily_seasonality=False
    )

    model.fit(df)

    future = model.make_future_dataframe(periods=days)
    forecast = model.predict(future)
    future_forecast = forecast.tail(days)

    result = []

    for _, row in future_forecast.iterrows():
        result.append({
            "ds": row["ds"].strftime("%Y-%m-%d"),
            "yhat": float(row["yhat"])
        })

    revenues = [r["yhat"] for r in result]

    total = sum(revenues)
    avg = total / len(revenues)

    highest = max(result, key=lambda x: x["yhat"])
    lowest = min(result, key=lambda x: x["yhat"])

    start_value = revenues[0]
    end_value = revenues[-1]

    growth = ((end_value - start_value) / start_value) * 100 if start_value != 0 else 0

    if growth > 5:
        trend = "increasing"
    elif growth < -5:
        trend = "decreasing"
    else:
        trend = "stable"

    explanation = (
        f"The forecast was generated using a Prophet time-series model trained on historical daily revenue. "
        f"The model detected seasonal patterns and long-term trends in the dataset. "
        f"The predicted trend is {trend}, with an estimated {growth:.2f}% change across the forecast window. "
        f"The highest predicted revenue occurs on {highest['ds']} at approximately ${highest['yhat']:,.2f}, "
        f"while the lowest occurs on {lowest['ds']} at approximately ${lowest['yhat']:,.2f}. "
        f"The average predicted daily revenue is about ${avg:,.2f}."
    )

    summary = {
        "total_revenue": round(total, 2),
        "avg_daily_revenue": round(avg, 2),
        "highest_day": highest["ds"],
        "highest_value": round(highest["yhat"], 2),
        "lowest_day": lowest["ds"],
        "lowest_value": round(lowest["yhat"], 2),
        "trend": trend,
        "growth_percent": round(growth, 2)
    }

    return {
        "status": "ok",
        "forecast": result,
        "summary": summary,
        "explanation": explanation
    }