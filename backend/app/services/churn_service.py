import csv
import math
from pathlib import Path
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
        if value is None:
            return 0.0
        text = str(value).replace(",", "").replace("$", "").strip()
        if text == "":
            return 0.0
        return float(text)
    except Exception:
        return 0.0


def clamp(value, min_value=0.0, max_value=1.0):
    return max(min_value, min(max_value, value))


def safe_min_max(value, min_value, max_value):
    if max_value <= min_value:
        return 0.0
    return (value - min_value) / (max_value - min_value)


def build_customer_features(csv_path: Path | None = None):
    data_path = csv_path or DEFAULT_DATA_PATH

    if not data_path.exists():
        return {
            "status": "error",
            "message": f"Dataset not found at {data_path}",
            "dataset": [],
        }

    customers = defaultdict(
        lambda: {
            "frequency": 0,
            "monetary": 0.0,
            "last_date": None,
        }
    )

    latest_date = None

    with open(data_path, newline="", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.DictReader(f)

        for row in reader:
            dt = parse_date(row.get("date"))
            if not dt:
                continue

            customer_id = str(row.get("customer_id") or "").strip()
            if not customer_id:
                continue

            revenue = parse_float(row.get("revenue"))

            customers[customer_id]["frequency"] += 1
            customers[customer_id]["monetary"] += revenue

            if (
                customers[customer_id]["last_date"] is None
                or dt > customers[customer_id]["last_date"]
            ):
                customers[customer_id]["last_date"] = dt

            if latest_date is None or dt > latest_date:
                latest_date = dt

    if latest_date is None or not customers:
        return {
            "status": "error",
            "message": "No valid customer transaction data found for churn analysis.",
            "dataset": [],
        }

    dataset = []

    for customer_id, values in customers.items():
        if values["last_date"] is None:
            continue

        recency = (latest_date - values["last_date"]).days

        dataset.append(
            {
                "customer_id": customer_id,
                "recency": int(recency),
                "frequency": int(values["frequency"]),
                "monetary": round(float(values["monetary"]), 2),
            }
        )

    if not dataset:
        return {
            "status": "error",
            "message": "No customer features could be built from the dataset.",
            "dataset": [],
        }

    return {
        "status": "ok",
        "message": "Customer features built successfully.",
        "dataset": dataset,
        "latest_date": latest_date.strftime("%Y-%m-%d"),
    }


def build_churn_predictions(dataset):
    recencies = [c["recency"] for c in dataset]
    frequencies = [c["frequency"] for c in dataset]
    monetaries = [c["monetary"] for c in dataset]

    min_recency, max_recency = min(recencies), max(recencies)
    min_frequency, max_frequency = min(frequencies), max(frequencies)
    min_monetary, max_monetary = min(monetaries), max(monetaries)

    predictions = []

    for customer in dataset:
        recency_score = safe_min_max(customer["recency"], min_recency, max_recency)
        frequency_score = 1.0 - safe_min_max(
            customer["frequency"], min_frequency, max_frequency
        )
        monetary_score = 1.0 - safe_min_max(
            customer["monetary"], min_monetary, max_monetary
        )

        raw_score = (
            0.55 * recency_score
            + 0.25 * frequency_score
            + 0.20 * monetary_score
        )

        churn_probability = clamp(1.0 / (1.0 + math.exp(-6 * (raw_score - 0.5))))
        churn_prediction = 1 if churn_probability >= 0.60 else 0

        if recency_score >= frequency_score and recency_score >= monetary_score:
            summary = "This customer is mainly at risk because they have not purchased recently."
        elif frequency_score >= recency_score and frequency_score >= monetary_score:
            summary = "This customer is mainly at risk because they purchase less frequently than others."
        else:
            summary = "This customer is mainly at risk because their spending value is lower than similar customers."

        predictions.append(
            {
                "customer_id": customer["customer_id"],
                "recency": customer["recency"],
                "frequency": customer["frequency"],
                "monetary": round(customer["monetary"], 2),
                "churn_probability": round(float(churn_probability), 4),
                "churn_prediction": int(churn_prediction),
                "xai": {
                    "feature_impacts": [
                        {"feature": "recency", "impact": round(recency_score, 4)},
                        {"feature": "frequency", "impact": round(frequency_score, 4)},
                        {"feature": "monetary", "impact": round(monetary_score, 4)},
                    ],
                    "summary": summary,
                },
            }
        )

    predictions.sort(key=lambda x: x["churn_probability"], reverse=True)
    return predictions


def predict_churn_for_all(csv_path: Path | None = None):
    feature_result = build_customer_features(csv_path)

    if feature_result["status"] != "ok":
        return {
            "status": "error",
            "message": feature_result["message"],
        }

    dataset = feature_result["dataset"]

    if len(dataset) < 10:
        return {
            "status": "error",
            "message": "Not enough customers for churn prediction.",
        }

    predictions = build_churn_predictions(dataset)
    predicted_risky = [p for p in predictions if p["churn_prediction"] == 1]

    return {
        "status": "ok",
        "total_customers": len(predictions),
        "predicted_churn_count": len(predicted_risky),
        "threshold": 0.60,
        "predictions": predictions,
        "top_10_risky_customers": predictions[:10],
        "latest_data_date": feature_result.get("latest_date"),
    }