import csv
import json
import time
from pathlib import Path
from datetime import datetime
from collections import defaultdict

from sklearn.metrics import roc_auc_score

from ..services.churn_service import build_customer_features, build_churn_predictions
from ..services.forecast_service import generate_forecast
from ..services.user_data_service import get_user_sus_path, create_empty_user_sus_file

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
        text = str(value).strip().replace(",", "").replace("$", "")
        if text == "":
            return 0.0
        return float(text)
    except Exception:
        return 0.0


def load_rows(csv_path: Path | None = None):
    data_path = csv_path or DEFAULT_DATA_PATH

    if not data_path.exists():
        return []

    with open(data_path, newline="", encoding="utf-8-sig", errors="replace") as f:
        return list(csv.DictReader(f))


def load_daily_revenue(csv_path: Path | None = None):
    rows = load_rows(csv_path)
    daily = defaultdict(float)

    for row in rows:
        dt = parse_date(row.get("date"))
        if not dt:
            continue

        revenue = parse_float(row.get("revenue"))
        daily[dt.strftime("%Y-%m-%d")] += revenue

    return [
        {"date": date, "revenue": round(value, 2)}
        for date, value in sorted(daily.items(), key=lambda x: x[0])
    ]


def compute_sales_by_year_local(csv_path: Path | None = None):
    rows = load_rows(csv_path)
    yearly = defaultdict(lambda: {"revenue": 0.0, "orders": 0, "customers": set()})

    for row in rows:
        dt = parse_date(row.get("date"))
        if not dt:
            continue

        year = dt.year
        yearly[year]["revenue"] += parse_float(row.get("revenue"))

        transaction_id = str(row.get("transaction_id") or "").strip()
        customer_id = str(row.get("customer_id") or "").strip()

        if transaction_id:
            yearly[year]["orders"] += 1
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
    return output


def compute_top_products_local(limit=5, csv_path: Path | None = None):
    rows = load_rows(csv_path)
    grouped = defaultdict(lambda: {"revenue": 0.0, "transactions": 0, "quantity": 0})

    for row in rows:
        product_id = str(row.get("product_id") or "").strip()
        if not product_id:
            continue

        grouped[product_id]["revenue"] += parse_float(row.get("revenue"))
        grouped[product_id]["transactions"] += 1

        quantity_value = row.get("quantity")
        try:
            grouped[product_id]["quantity"] += (
                int(float(str(quantity_value).strip()))
                if quantity_value not in [None, ""]
                else 0
            )
        except Exception:
            pass

    ranked = sorted(
        [
            {
                "product_id": product_id,
                "revenue": round(values["revenue"], 2),
                "transactions": int(values["transactions"]),
                "quantity_sold": int(values["quantity"]),
            }
            for product_id, values in grouped.items()
        ],
        key=lambda x: x["revenue"],
        reverse=True,
    )

    return ranked[:limit]


def evaluate_forecast_mape(csv_path: Path | None = None):
    daily = load_daily_revenue(csv_path)

    if len(daily) < 21:
        return {
            "status": "pending",
            "value": None,
            "value_display": "Pending",
            "target": "< 10.0%",
            "met_target": False,
            "message": "Not enough daily history to evaluate forecast reliably.",
        }

    holdout = daily[-14:]
    history = daily[:-14]

    if len(history) < 7:
        return {
            "status": "pending",
            "value": None,
            "value_display": "Pending",
            "target": "< 10.0%",
            "met_target": False,
            "message": "Not enough historical data before holdout window.",
        }

    actuals = []
    forecasts = []
    rolling_history = [item["revenue"] for item in history]

    for item in holdout:
        lookback = rolling_history[-7:] if len(rolling_history) >= 7 else rolling_history
        predicted = sum(lookback) / len(lookback) if lookback else 0.0
        actual = item["revenue"]

        actuals.append(actual)
        forecasts.append(predicted)
        rolling_history.append(actual)

    valid_pairs = [(a, f) for a, f in zip(actuals, forecasts) if a is not None and a > 1.0]

    if not valid_pairs:
        return {
            "status": "pending",
            "value": None,
            "value_display": "Pending",
            "target": "< 10.0%",
            "met_target": False,
            "message": "Actual values are too small to compute a stable MAPE.",
        }

    mape = (sum(abs((a - f) / a) for a, f in valid_pairs) / len(valid_pairs)) * 100.0
    mape = round(mape, 2)

    return {
        "status": "ok",
        "value": mape,
        "value_display": f"{mape:.2f}%",
        "target": "< 10.0%",
        "met_target": mape < 10.0,
        "message": "Forecast evaluated on the last 14 days using rolling holdout validation with safe MAPE filtering.",
    }


def evaluate_churn_auc(csv_path: Path | None = None):
    feature_result = build_customer_features(csv_path)

    if feature_result["status"] != "ok":
        return {
            "status": "pending",
            "value": None,
            "value_display": "Pending",
            "target": "> 0.75",
            "met_target": False,
            "message": feature_result["message"],
        }

    dataset = feature_result["dataset"]
    if len(dataset) < 10:
        return {
            "status": "pending",
            "value": None,
            "value_display": "Pending",
            "target": "> 0.75",
            "met_target": False,
            "message": "Not enough customers to evaluate churn model.",
        }

    predictions = build_churn_predictions(dataset)

    recencies = sorted([c["recency"] for c in dataset])
    threshold_index = int(len(recencies) * 0.75)
    threshold_index = min(max(threshold_index, 0), len(recencies) - 1)
    recency_threshold = recencies[threshold_index]

    y_true = []
    y_score = []

    prediction_map = {p["customer_id"]: p for p in predictions}

    for customer in dataset:
        customer_id = customer["customer_id"]
        label = 1 if customer["recency"] >= recency_threshold else 0
        score = prediction_map[customer_id]["churn_probability"]

        y_true.append(label)
        y_score.append(score)

    if len(set(y_true)) < 2:
        return {
            "status": "pending",
            "value": None,
            "value_display": "Pending",
            "target": "> 0.75",
            "met_target": False,
            "message": "Need both churn and non-churn examples to compute AUC.",
        }

    auc = round(float(roc_auc_score(y_true, y_score)), 4)

    return {
        "status": "ok",
        "value": auc,
        "value_display": f"{auc:.4f}",
        "target": "> 0.75",
        "met_target": auc > 0.75,
        "message": "Churn evaluated using customer recency-derived labels and model risk probabilities.",
    }


def evaluate_response_time(csv_path: Path | None = None):
    checks = []

    def timed_call(label, fn):
        start = time.perf_counter()
        error = None
        try:
            fn()
        except Exception as exc:
            error = str(exc)
        seconds = time.perf_counter() - start
        checks.append(
            {
                "label": label,
                "seconds": round(seconds, 4),
                "error": error,
            }
        )

    timed_call("Sales by Year", lambda: compute_sales_by_year_local(csv_path))
    timed_call("Top Products", lambda: compute_top_products_local(5, csv_path))
    timed_call("Forecast (7 days)", lambda: generate_forecast(7, csv_path))
    timed_call("Churn Prediction", lambda: evaluate_churn_auc(csv_path))

    successful = [c["seconds"] for c in checks if not c["error"]]
    avg_seconds = round(sum(successful) / len(successful), 4) if successful else None

    if avg_seconds is None:
        return {
            "status": "pending",
            "value": None,
            "value_display": "Pending",
            "target": "< 5.0s",
            "met_target": False,
            "message": "No successful endpoint timings were recorded.",
            "checks": checks,
        }

    return {
        "status": "ok",
        "value": avg_seconds,
        "value_display": f"{avg_seconds:.4f}s",
        "target": "< 5.0s",
        "met_target": avg_seconds < 5.0,
        "message": "Average response time measured across analytics and model endpoints.",
        "checks": checks,
    }


def calculate_sus_score(responses):
    total = 0
    for index, answer in enumerate(responses, start=1):
        value = int(answer)
        if index % 2 == 1:
            total += value - 1
        else:
            total += 5 - value
    return round(total * 2.5, 2)


def get_sus_grade(score):
    if score >= 80:
        return "Excellent"
    if score >= 70:
        return "Good"
    if score >= 50:
        return "Acceptable"
    return "Needs Review"


def save_sus_result(user_id, name, role, responses, comments=""):
    sus_path = create_empty_user_sus_file(user_id)

    score = calculate_sus_score(responses)
    grade = get_sus_grade(score)

    record = {
        "name": name.strip() if name else "Anonymous",
        "role": role.strip() if role else "User",
        "responses": [int(x) for x in responses],
        "score": score,
        "grade": grade,
        "comments": (comments or "").strip(),
        "submitted_at": datetime.now().isoformat(),
    }

    payload = {"results": []}
    if sus_path.exists():
        try:
            with open(sus_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict) and isinstance(loaded.get("results"), list):
                    payload = loaded
        except Exception:
            payload = {"results": []}

    payload["results"].append(record)

    with open(sus_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    return record


def evaluate_sus(user_id=None):
    if not user_id:
        return {
            "status": "pending",
            "value": None,
            "value_display": "Pending",
            "target": "> 70.0",
            "met_target": False,
            "message": "No authenticated user found for SUS evaluation.",
        }

    sus_path = get_user_sus_path(user_id)

    if not sus_path.exists():
        return {
            "status": "pending",
            "value": None,
            "value_display": "Pending",
            "target": "> 70.0",
            "met_target": False,
            "message": "No usability responses have been submitted yet.",
        }

    try:
        with open(sus_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
    except Exception:
        payload = {"results": []}

    results = payload.get("results", []) if isinstance(payload, dict) else []

    if not results:
        return {
            "status": "pending",
            "value": None,
            "value_display": "Pending",
            "target": "> 70.0",
            "met_target": False,
            "message": "No usability responses have been submitted yet.",
        }

    scores = [float(item.get("score", 0)) for item in results if item.get("score") is not None]

    if not scores:
        return {
            "status": "pending",
            "value": None,
            "value_display": "Pending",
            "target": "> 70.0",
            "met_target": False,
            "message": "Usability responses are present, but no valid SUS scores were found.",
        }

    avg_score = round(sum(scores) / len(scores), 2)
    latest = results[-1]
    grade = get_sus_grade(avg_score)

    return {
        "status": "ok",
        "value": avg_score,
        "value_display": f"{avg_score:.2f}",
        "target": "> 70.0",
        "met_target": avg_score > 70.0,
        "message": f"SUS based on {len(scores)} submitted response(s). Current average usability grade: {grade}. Latest submission scored {latest.get('score', 0):.2f}.",
        "responses_count": len(scores),
        "latest_submission": latest,
        "grade": grade,
    }


def get_full_evaluation_summary(csv_path: Path | None = None, token: str | None = None):
    forecast = evaluate_forecast_mape(csv_path)
    churn = evaluate_churn_auc(csv_path)
    response_time = evaluate_response_time(csv_path)

    sus = {"status": "pending", "value": None, "value_display": "Pending", "target": "> 70.0", "met_target": False, "message": "No usability responses have been submitted yet."}
    if token:
        from ..services.user_data_service import get_user_from_token
        user, error = get_user_from_token(token)
        if not error and user:
            sus = evaluate_sus(user["id"])

    measurable_metrics = [forecast, churn, response_time]
    measurable_met = sum(1 for item in measurable_metrics if item.get("met_target"))
    measurable_total = len(measurable_metrics)

    if measurable_met == measurable_total and measurable_total > 0:
        overall_status = "passed"
    elif measurable_met > 0:
        overall_status = "partial"
    else:
        overall_status = "failed"

    return {
        "status": "ok",
        "overall_status": overall_status,
        "generated_at": datetime.now().isoformat(),
        "summary": {
            "measurable_targets_met": measurable_met,
            "measurable_targets_total": measurable_total,
        },
        "metrics": {
            "forecast": forecast,
            "churn": churn,
            "response_time": response_time,
            "sus": sus,
        },
    }