import re
import csv
import math
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from .llm_service import ask_llm

from ..services.forecast_service import generate_forecast
from ..services.churn_service import predict_churn_for_all
from ..services.price_service import recommend_price
from ..services.inventory_service import recommend_inventory
from ..routers.analytics_router import (
    top_products,
    sales_by_year,
    top_profitable_products,
    revenue_by_category,
    profit_by_category,
)

DATA_PATH = Path(__file__).resolve().parents[3] / "ml" / "data" / "transactions.csv"

SESSION_MEMORY = {}


def get_session_memory(session_id: str):
    if session_id not in SESSION_MEMORY:
        SESSION_MEMORY[session_id] = {
            "last_chart": None,
            "last_charts": [],
            "last_intent": None,
            "last_entities": {},
            "last_result_meta": {},
            "last_reply": "",
            "history": [],
        }
    return SESSION_MEMORY[session_id]


def update_session_memory(
    session_id: str,
    intent: str = None,
    chart=None,
    charts=None,
    entities=None,
    result_meta=None,
    reply: str = None,
    user_message: str = None,
):
    memory = get_session_memory(session_id)

    if intent:
        memory["last_intent"] = intent

    if chart:
        memory["last_chart"] = chart

    if charts is not None:
        memory["last_charts"] = charts
        if charts:
            memory["last_chart"] = charts[0]

    if entities:
        memory["last_entities"] = entities

    if result_meta is not None:
        memory["last_result_meta"] = result_meta

    if reply is not None:
        memory["last_reply"] = reply

    if user_message:
        memory["history"].append(user_message)
        memory["history"] = memory["history"][-12:]

    return memory


def extract_product_id(message: str):
    match = re.search(r"\b[A-Z]{3}-[A-Z]{2}-\d{8}\b", message.upper())
    return match.group(0) if match else None


def extract_year(message: str):
    match = re.search(r"\b(19|20)\d{2}\b", message)
    return int(match.group(0)) if match else None


def extract_forecast_days(message: str):
    msg = message.lower()

    week_match = re.search(r"(\d+)\s*week", msg)
    if week_match:
        return int(week_match.group(1)) * 7

    day_match = re.search(r"(\d+)\s*day", msg)
    if day_match:
        return int(day_match.group(1))

    if "next week" in msg:
        return 7

    if "2 weeks" in msg or "two weeks" in msg:
        return 14

    if "30 days" in msg:
        return 30

    return 7


def load_rows():
    if not DATA_PATH.exists():
        return None

    with open(DATA_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def parse_date(value: str):
    try:
        return datetime.strptime((value or "").strip(), "%Y-%m-%d")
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


def text_result(reply: str, chart=None, charts=None, result_meta=None):
    return {
        "reply": reply,
        "chart": chart,
        "charts": charts or ([] if chart is None else [chart]),
        "result_meta": result_meta or {},
    }


def build_chart(chart_type: str, title: str, data: list, value_label: str = "Value"):
    return {
        "type": chart_type,
        "title": title,
        "data": data,
        "value_label": value_label,
    }


def convert_chart_type(chart: dict | None, requested_type: str):
    if not chart:
        return None

    allowed = {"bar", "line", "pie"}
    if requested_type not in allowed:
        return chart

    new_chart = dict(chart)
    new_chart["type"] = requested_type
    return new_chart


def convert_charts_type(charts: list, requested_type: str):
    return [convert_chart_type(chart, requested_type) for chart in charts]


def explain_chart_with_llm(user_message: str, last_chart: dict):
    chart_title = last_chart.get("title", "Chart")
    chart_type = last_chart.get("type", "unknown")
    data = last_chart.get("data", [])

    if not data:
        return text_result("I don't have enough chart data to explain it clearly.")

    top_item = max(data, key=lambda x: x.get("value", 0))
    low_item = min(data, key=lambda x: x.get("value", 0))

    prompt = f"""
You are an AI Business Assistant.

Explain this chart clearly and concisely in business language.
Do not invent facts beyond the chart data.
Mention the highest item, the lowest item, and the overall pattern.

User request:
{user_message}

Chart title:
{chart_title}

Chart type:
{chart_type}

Chart data:
{data}

Highest item:
{top_item}

Lowest item:
{low_item}

Answer:
"""
    explanation = ask_llm(prompt, context="")
    return text_result(explanation)


def generate_business_insight(intent: str, metrics: dict):
    if intent == "forecast":
        trend = metrics.get("trend", "stable")
        growth = metrics.get("growth_percent", 0)
        highest_day = metrics.get("highest_day", "N/A")
        if trend == "increasing":
            return (
                f"Business insight: the short-term forecast is trending upward by {growth:.2f}%, "
                f"which suggests positive sales momentum. Consider preparing stock and promotions "
                f"around the peak day on {highest_day}."
            )
        if trend == "decreasing":
            return (
                f"Business insight: the short-term forecast is declining by {abs(growth):.2f}%, "
                f"which may signal weaker demand ahead. Consider checking pricing, promotions, "
                f"or customer activity before the slowdown deepens."
            )
        return (
            "Business insight: the forecast is relatively stable, suggesting no major short-term "
            "demand swings. This is useful for steady planning and controlled inventory decisions."
        )

    if intent == "churn":
        total = metrics.get("total_customers", 0)
        risky = metrics.get("predicted_churn_count", 0)
        churn_rate = (risky / total * 100) if total else 0
        if churn_rate >= 30:
            return (
                f"Business insight: churn risk is high at {churn_rate:.1f}% of evaluated customers. "
                f"This suggests retention should be a priority, especially for your highest-risk segment."
            )
        if churn_rate >= 15:
            return (
                f"Business insight: churn risk is moderate at {churn_rate:.1f}%. "
                f"Targeted follow-ups and loyalty actions could help reduce losses."
            )
        return (
            f"Business insight: churn risk is relatively controlled at {churn_rate:.1f}%, "
            f"which suggests customer retention is currently stable."
        )

    if intent == "top_products":
        top_revenue = metrics.get("top_revenue", 0)
        second_revenue = metrics.get("second_revenue", 0)
        top_product = metrics.get("top_product", "N/A")
        if second_revenue > 0:
            gap = ((top_revenue - second_revenue) / second_revenue) * 100
            if gap >= 20:
                return (
                    f"Business insight: {top_product} clearly leads the product mix, outperforming the next product "
                    f"by about {gap:.1f}%. This suggests strong demand concentration around one key product."
                )
        return (
            "Business insight: your top products are performing closely, which suggests a relatively balanced "
            "product portfolio rather than reliance on only one item."
        )

    if intent == "product_profit":
        top_profit = metrics.get("top_profit", 0)
        top_product = metrics.get("top_product", "N/A")
        return (
            f"Business insight: {top_product} is currently your strongest profit driver at "
            f"${top_profit:,.2f}. This product may be a good candidate for promotion or stock prioritization."
        )

    if intent == "category_revenue":
        top_category = metrics.get("top_category", "N/A")
        top_revenue = metrics.get("top_revenue", 0)
        return (
            f"Business insight: {top_category} is your leading revenue category at ${top_revenue:,.2f}. "
            f"This suggests customer demand is strongest in that segment."
        )

    if intent == "category_profit":
        top_category = metrics.get("top_category", "N/A")
        top_profit = metrics.get("top_profit", 0)
        return (
            f"Business insight: {top_category} is your strongest profit category at ${top_profit:,.2f}. "
            f"This means it contributes the most value, not just sales volume."
        )

    if intent == "sales_by_year":
        earliest_year = metrics.get("earliest_year")
        latest_year = metrics.get("latest_year")
        earliest_revenue = metrics.get("earliest_revenue", 0)
        latest_revenue = metrics.get("latest_revenue", 0)

        if earliest_year is not None and latest_year is not None and earliest_revenue > 0:
            growth = ((latest_revenue - earliest_revenue) / earliest_revenue) * 100
            if growth > 0:
                return (
                    f"Business insight: revenue has grown by {growth:.1f}% from {earliest_year} to {latest_year}, "
                    f"showing a positive long-term business trend."
                )
            if growth < 0:
                return (
                    f"Business insight: revenue has declined by {abs(growth):.1f}% from {earliest_year} to {latest_year}, "
                    f"which may indicate a long-term performance issue worth investigating."
                )
        return (
            "Business insight: yearly sales appear relatively stable, which can support more predictable planning."
        )

    if intent == "customer_growth":
        growth = metrics.get("growth_percent", 0)
        if growth > 0:
            return (
                f"Business insight: your customer base is growing by {growth:.2f}%, which is a positive sign "
                f"for future revenue potential."
            )
        if growth < 0:
            return (
                f"Business insight: your customer base is shrinking by {abs(growth):.2f}%, which may reduce "
                f"future sales opportunities unless acquisition improves."
            )
        return "Business insight: your customer base is stable with little change."

    if intent == "price":
        action = metrics.get("action", "maintain")
        return (
            f"Business insight: the pricing model suggests you should {action} the product price, "
            f"which may improve commercial performance if demand remains stable."
        )

    if intent == "inventory":
        urgency = metrics.get("urgency", "monitor stock closely")
        return (
            f"Business insight: inventory analysis suggests you should {urgency}. "
            f"This helps reduce stockout risk while keeping inventory more controlled."
        )

    if intent == "overview":
        revenue = metrics.get("total_revenue", 0)
        orders = metrics.get("total_orders", 0)
        customers = metrics.get("active_customers", 0)
        return (
            f"Business insight: your current dataset shows ${revenue:,.2f} in revenue across "
            f"{orders} orders and {customers} active customers, giving a solid baseline view of performance."
        )

    if intent == "anomaly":
        anomaly_count = metrics.get("anomaly_count", 0)
        spike_count = metrics.get("spike_count", 0)
        drop_count = metrics.get("drop_count", 0)
        if anomaly_count == 0:
            return "Business insight: revenue appears relatively stable with no major abnormal spikes or drops."
        return (
            f"Business insight: I found {anomaly_count} unusual revenue days, including "
            f"{spike_count} spike(s) and {drop_count} drop(s). These are good candidates for deeper investigation."
        )

    if intent == "monthly_query":
        direction = metrics.get("direction", "stable")
        if direction == "up":
            return "Business insight: the recent monthly movement is positive, which suggests improving sales momentum."
        if direction == "down":
            return "Business insight: the recent monthly movement is negative, which may need attention in demand, pricing, or retention."
        return "Business insight: monthly performance appears stable without a major shift."

    if intent == "product_drilldown":
        revenue = metrics.get("revenue", 0)
        transactions = metrics.get("transactions", 0)
        if transactions >= 20 and revenue > 0:
            return (
                f"Business insight: this product has meaningful sales activity with ${revenue:,.2f} revenue "
                f"across {transactions} transactions, so it is worth active monitoring."
            )
        if transactions > 0:
            return (
                "Business insight: this product exists in the dataset, but activity is relatively limited. "
                "Consider validating whether it should be promoted, repriced, or deprioritized."
            )
        return "Business insight: this product has very little visible activity in the dataset."

    if intent == "dashboard_summary":
        trend = metrics.get("forecast_trend", "stable")
        churn_risk_count = metrics.get("churn_risk_count", 0)
        top_product = metrics.get("top_product", "N/A")
        top_category = metrics.get("top_category", "N/A")
        anomaly_count = metrics.get("anomaly_count", 0)

        summary_parts = [
            f"Business insight: your overall business position is currently supported by {top_product} as the leading product"
            if top_product != "N/A"
            else "Business insight: your overall business position can be summarized using your current revenue, customer, and forecast trends."
        ]

        if top_category != "N/A":
            summary_parts.append(f"and {top_category} as the strongest category.")

        if trend == "increasing":
            summary_parts.append("Short-term demand looks positive based on the forecast.")
        elif trend == "decreasing":
            summary_parts.append("Short-term demand looks weaker and may need intervention.")
        else:
            summary_parts.append("Short-term demand looks stable.")

        if churn_risk_count > 0:
            summary_parts.append(
                f"There are currently {churn_risk_count} customers flagged as churn risk, so retention should stay under review."
            )

        if anomaly_count > 0:
            summary_parts.append(
                f"I also found {anomaly_count} unusual revenue day(s), which may be useful to investigate for hidden opportunities or problems."
            )

        return " ".join(summary_parts)

    if intent == "product_priority":
        top_product = metrics.get("top_product", "N/A")
        score = metrics.get("score", 0)
        reason = metrics.get("reason", "")
        return (
            f"Business insight: {top_product} is the strongest current priority candidate with a composite score of "
            f"{score:.2f}. {reason}"
        )

    return ""


def compute_daily_revenue(rows):
    daily = defaultdict(float)

    for row in rows:
        dt = parse_date(row.get("date"))
        if not dt:
            continue

        revenue = parse_float(row.get("revenue"))
        day_key = dt.strftime("%Y-%m-%d")
        daily[day_key] += revenue

    return [
        {"date": day, "revenue": round(value, 2)}
        for day, value in sorted(daily.items(), key=lambda x: x[0])
    ]


def compute_monthly_revenue(rows):
    monthly = defaultdict(float)

    for row in rows:
        dt = parse_date(row.get("date"))
        if not dt:
            continue

        revenue = parse_float(row.get("revenue"))
        month_key = dt.strftime("%Y-%m")
        monthly[month_key] += revenue

    return [
        {"month": month, "revenue": round(value, 2)}
        for month, value in sorted(monthly.items(), key=lambda x: x[0])
    ]


def detect_revenue_anomalies(z_threshold: float = 2.0):
    rows = load_rows()
    if rows is None:
        return {
            "status": "error",
            "message": "I couldn't access the transaction dataset right now.",
        }

    daily_data = compute_daily_revenue(rows)

    if len(daily_data) < 5:
        return {
            "status": "error",
            "message": "I need more daily sales data to detect anomalies.",
        }

    revenues = [item["revenue"] for item in daily_data]
    mean = sum(revenues) / len(revenues)

    variance = sum((x - mean) ** 2 for x in revenues) / len(revenues)
    std_dev = math.sqrt(variance)

    if std_dev == 0:
        return {
            "status": "ok",
            "mean": round(mean, 2),
            "std_dev": 0.0,
            "anomalies": [],
            "daily_data": daily_data,
        }

    anomalies = []
    for item in daily_data:
        z_score = (item["revenue"] - mean) / std_dev
        if abs(z_score) >= z_threshold:
            anomaly_type = "spike" if z_score > 0 else "drop"
            anomalies.append(
                {
                    "date": item["date"],
                    "revenue": round(item["revenue"], 2),
                    "z_score": round(z_score, 2),
                    "type": anomaly_type,
                }
            )

    return {
        "status": "ok",
        "mean": round(mean, 2),
        "std_dev": round(std_dev, 2),
        "anomalies": anomalies,
        "daily_data": daily_data,
    }


def extract_requested_chart_type(message: str):
    msg = message.lower()
    if "pie chart" in msg or "make it pie" in msg or "show as pie" in msg:
        return "pie"
    if "line chart" in msg or "make it line" in msg or "show as line" in msg:
        return "line"
    if "bar chart" in msg or "make it bar" in msg or "show as bar" in msg:
        return "bar"
    return None


def is_followup_message(message: str):
    msg = message.lower().strip()
    followup_phrases = [
        "tell me more",
        "go deeper",
        "explain that",
        "explain this",
        "what does that mean",
        "what about the top one",
        "what about the top product",
        "what about that product",
        "what about that category",
        "analyze that",
        "analyze the top one",
        "show me a chart",
        "show chart",
        "visualize that",
        "visualize it",
        "make it a",
        "show it as",
        "why that one",
        "why this product",
    ]
    return any(phrase in msg for phrase in followup_phrases)


def build_followup_context_reply(memory: dict):
    last_intent = memory.get("last_intent")
    last_meta = memory.get("last_result_meta", {})

    if not last_intent:
        return "I need a previous analysis first before I can continue that follow-up."

    if last_intent == "top_products":
        top_product_id = last_meta.get("top_product_id")
        if top_product_id:
            return f"The top product from the previous result was {top_product_id}."

    if last_intent == "product_profit":
        top_product_id = last_meta.get("top_product_id")
        if top_product_id:
            return f"The top profitable product from the previous result was {top_product_id}."

    if last_intent == "category_revenue":
        top_category = last_meta.get("top_category")
        if top_category:
            return f"The top category from the previous result was {top_category}."

    if last_intent == "category_profit":
        top_category = last_meta.get("top_category")
        if top_category:
            return f"The most profitable category from the previous result was {top_category}."

    if last_intent == "churn":
        top_customer = last_meta.get("top_customer_id")
        if top_customer:
            return f"The highest-risk customer from the previous result was {top_customer}."

    if last_intent == "product_priority":
        top_product_id = last_meta.get("top_product_id")
        if top_product_id:
            return f"The previously recommended priority product was {top_product_id}."

    return "I can continue from the previous result, but I need a little more detail on what you want me to expand."


def build_product_priority_engine():
    rows = load_rows()
    if rows is None:
        return {"status": "error", "message": "I couldn't access the transaction dataset right now."}

    grouped = defaultdict(
        lambda: {
            "revenue": 0.0,
            "profit": 0.0,
            "transactions": 0,
        }
    )

    for row in rows:
        product_id = str(row.get("product_id") or "").strip().upper()
        if not product_id:
            continue

        revenue = parse_float(row.get("revenue"))
        if str(row.get("profit_estimate", "")).strip():
            profit = parse_float(row.get("profit_estimate"))
        elif str(row.get("profit", "")).strip():
            profit = parse_float(row.get("profit"))
        else:
            profit = revenue * 0.30

        grouped[product_id]["revenue"] += revenue
        grouped[product_id]["profit"] += profit
        grouped[product_id]["transactions"] += 1

    if not grouped:
        return {"status": "error", "message": "I couldn't find enough product data to build a priority engine."}

    max_revenue = max(v["revenue"] for v in grouped.values()) or 1.0
    max_profit = max(v["profit"] for v in grouped.values()) or 1.0
    max_transactions = max(v["transactions"] for v in grouped.values()) or 1.0

    ranked = []

    for product_id, values in grouped.items():
        revenue_score = values["revenue"] / max_revenue
        profit_score = values["profit"] / max_profit
        transaction_score = values["transactions"] / max_transactions

        price_signal = 0.0
        inventory_signal = 0.0
        pricing_action = "unknown"
        inventory_urgency = "unknown"

        price_result = recommend_price(product_id)
        if price_result.get("status") == "ok":
            recommended_price = price_result.get("recommended_price", 0)
            avg_unit_price = price_result.get("avg_unit_price", 0)
            if recommended_price > avg_unit_price:
                price_signal = 1.0
                pricing_action = "increase"
            elif recommended_price < avg_unit_price:
                price_signal = 0.4
                pricing_action = "reduce"
            else:
                price_signal = 0.7
                pricing_action = "maintain"

        inventory_result = recommend_inventory(product_id)
        if inventory_result.get("status") == "ok":
            reorder_point = inventory_result.get("reorder_point", 0)
            if reorder_point >= 40:
                inventory_signal = 1.0
                inventory_urgency = "restock soon"
            elif reorder_point >= 20:
                inventory_signal = 0.7
                inventory_urgency = "monitor stock closely"
            else:
                inventory_signal = 0.4
                inventory_urgency = "low urgency"

        composite_score = (
            revenue_score * 0.35
            + profit_score * 0.30
            + transaction_score * 0.20
            + price_signal * 0.10
            + inventory_signal * 0.05
        ) * 100

        ranked.append(
            {
                "product_id": product_id,
                "revenue": round(values["revenue"], 2),
                "profit": round(values["profit"], 2),
                "transactions": int(values["transactions"]),
                "pricing_action": pricing_action,
                "inventory_urgency": inventory_urgency,
                "priority_score": round(composite_score, 2),
            }
        )

    ranked.sort(key=lambda x: x["priority_score"], reverse=True)

    return {
        "status": "ok",
        "ranked_products": ranked,
    }


def reply_product_priority():
    result = build_product_priority_engine()
    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't build the product priority recommendation right now."))

    ranked = result.get("ranked_products", [])
    if not ranked:
        return text_result("I couldn't find enough product data to rank product priorities.")

    top = ranked[0]
    second = ranked[1] if len(ranked) > 1 else None

    reason_parts = []
    reason_parts.append(f"It combines strong revenue (${top['revenue']:,.2f})")
    reason_parts.append(f"estimated profit (${top['profit']:,.2f})")
    reason_parts.append(f"and transaction volume ({top['transactions']} transactions)")

    if top["pricing_action"] != "unknown":
        reason_parts.append(f"with a pricing signal to {top['pricing_action']} price")

    if top["inventory_urgency"] != "unknown":
        reason_parts.append(f"and inventory signal: {top['inventory_urgency']}")

    reason_text = ", ".join(reason_parts) + "."

    gap_text = ""
    if second:
        gap = top["priority_score"] - second["priority_score"]
        gap_text = (
            f" It leads the next product ({second['product_id']}) by {gap:.2f} priority points."
        )

    insight = generate_business_insight(
        "product_priority",
        {
            "top_product": top["product_id"],
            "score": top["priority_score"],
            "reason": reason_text,
        },
    )

    chart = build_chart(
        chart_type="bar",
        title="Product Priority Ranking",
        data=[
            {"label": item["product_id"], "value": item["priority_score"]}
            for item in ranked[:10]
        ],
        value_label="Priority Score",
    )

    reply = (
        f"The best product to prioritize right now is {top['product_id']} with a priority score of {top['priority_score']:.2f}. "
        f"{reason_text}{gap_text}\n\n{insight}"
    )

    return text_result(
        reply,
        chart=chart,
        result_meta={
            "top_product_id": top["product_id"],
            "priority_score": top["priority_score"],
            "ranked_products": ranked[:10],
        },
    )


def reply_strategic_analysis():
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the dataset to analyze the business.")

    issues = []
    opportunities = []

    try:
        forecast = generate_forecast(7)
        if forecast.get("status") == "ok":
            trend = forecast.get("summary", {}).get("trend", "stable")
            growth = forecast.get("summary", {}).get("growth_percent", 0)

            if trend == "decreasing":
                issues.append(
                    f"Short-term revenue forecast is declining by {abs(growth):.2f}%."
                )
            elif trend == "increasing":
                opportunities.append(
                    f"Short-term revenue forecast is growing by {growth:.2f}%."
                )
    except Exception:
        pass

    try:
        churn = predict_churn_for_all()
        if churn.get("status") == "ok":
            total = churn.get("total_customers", 0)
            risky = churn.get("predicted_churn_count", 0)

            if total > 0:
                churn_rate = risky / total * 100

                if churn_rate > 25:
                    issues.append(
                        f"Customer churn risk is high at {churn_rate:.1f}%."
                    )
                elif churn_rate > 10:
                    issues.append(
                        f"Customer churn risk is moderate at {churn_rate:.1f}%."
                    )
    except Exception:
        pass

    try:
        products = top_products(5)
        if products.get("status") == "ok":
            items = products.get("top_products", [])

            if len(items) >= 2:
                top = items[0]["revenue"]
                second = items[1]["revenue"]

                if second > 0:
                    dependency = top / second

                    if dependency > 1.8:
                        issues.append(
                            "Revenue appears heavily dependent on a single product."
                        )
                    else:
                        opportunities.append(
                            "Revenue is balanced across multiple products."
                        )
    except Exception:
        pass

    try:
        categories = profit_by_category(10)
        if categories.get("status") == "ok" and categories.get("categories"):
            top = categories["categories"][0]
            opportunities.append(
                f"The {top['category']} category is highly profitable."
            )
    except Exception:
        pass

    try:
        anomalies = detect_revenue_anomalies()
        if anomalies.get("status") == "ok":
            count = len(anomalies.get("anomalies", []))
            if count > 0:
                issues.append(
                    f"{count} unusual revenue spikes or drops were detected."
                )
    except Exception:
        pass

    reply = "Strategic Business Analysis:\n\n"

    if issues:
        reply += "Main Risks:\n"
        for i, issue in enumerate(issues[:3], 1):
            reply += f"{i}. {issue}\n"

    if opportunities:
        reply += "\nKey Opportunities:\n"
        for i, opp in enumerate(opportunities[:3], 1):
            reply += f"{i}. {opp}\n"

    if not issues and not opportunities:
        reply += "The dataset does not show major risks or opportunities right now."

    chart = build_chart(
        "bar",
        "Strategic Factors",
        [
            {"label": "Risks", "value": len(issues)},
            {"label": "Opportunities", "value": len(opportunities)},
        ],
        "Count",
    )

    return text_result(
        reply,
        chart=chart,
        result_meta={"issues": issues, "opportunities": opportunities},
    )


def reply_auto_business_insights():
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the dataset to generate automatic business insights.")

    insights = []
    charts = []
    result_meta = {}

    forecast_result = generate_forecast(7)
    if forecast_result.get("status") == "ok":
        summary = forecast_result.get("summary", {})
        trend = summary.get("trend", "stable")
        growth = summary.get("growth_percent", 0)
        highest_day = summary.get("highest_day", "N/A")

        if trend == "increasing":
            insights.append(
                f"1. Forecast insight: short-term sales are increasing by {growth:.2f}%, with the strongest day expected on {highest_day}."
            )
        elif trend == "decreasing":
            insights.append(
                f"1. Forecast insight: short-term sales are decreasing by {abs(growth):.2f}%, which may require immediate attention."
            )
        else:
            insights.append(
                "1. Forecast insight: short-term sales are stable, suggesting predictable near-term demand."
            )

        result_meta["forecast_trend"] = trend

    churn_result = predict_churn_for_all()
    if churn_result.get("status") == "ok":
        total = churn_result.get("total_customers", 0)
        risky = churn_result.get("predicted_churn_count", 0)
        churn_rate = (risky / total * 100) if total else 0
        insights.append(
            f"2. Customer insight: {risky} customer(s) are currently at risk of churn, which is {churn_rate:.1f}% of evaluated customers."
        )
        result_meta["churn_risk"] = risky

    top_product_result = top_products(5)
    if top_product_result.get("status") == "ok" and top_product_result.get("top_products"):
        items = top_product_result["top_products"]
        top_product = items[0]
        insights.append(
            f"3. Product insight: {top_product['product_id']} is your strongest product with ${top_product['revenue']:,.2f} revenue."
        )
        result_meta["top_product_id"] = top_product["product_id"]

        charts.append(
            build_chart(
                "bar",
                "Top Products by Revenue",
                top_product_result.get("chart_data", []),
                "Revenue",
            )
        )

    category_result = profit_by_category(10)
    if category_result.get("status") == "ok" and category_result.get("categories"):
        top_category = category_result["categories"][0]
        insights.append(
            f"4. Category insight: {top_category['category']} is your strongest profit category with ${top_category['profit']:,.2f} estimated profit."
        )
        result_meta["top_category"] = top_category["category"]

        charts.append(
            build_chart(
                "pie",
                "Profit by Category",
                category_result.get("chart_data", []),
                "Profit",
            )
        )

    anomaly_result = detect_revenue_anomalies()
    if anomaly_result.get("status") == "ok":
        anomaly_count = len(anomaly_result.get("anomalies", []))
        if anomaly_count > 0:
            insights.append(
                f"5. Anomaly insight: I detected {anomaly_count} unusual revenue day(s), which may indicate events worth investigating."
            )
        else:
            insights.append(
                "5. Anomaly insight: I did not detect major abnormal revenue spikes or drops."
            )
        result_meta["anomaly_count"] = anomaly_count

    monthly_data = compute_monthly_revenue(rows)
    if monthly_data:
        charts.insert(
            0,
            build_chart(
                "line",
                "Monthly Revenue Trend",
                [{"label": item["month"], "value": item["revenue"]} for item in monthly_data[-12:]],
                "Revenue",
            )
        )

    if not insights:
        return text_result("I couldn't generate meaningful automatic insights right now.")

    reply = "Automatic Business Insights:\n\n" + "\n".join(insights)
    reply += "\n\nOverall summary: these insights highlight the main revenue trend, retention pressure, strongest product and category, and whether unusual sales behavior exists in the dataset."

    result_meta["insights"] = insights
    primary_chart = charts[0] if charts else None
    return text_result(reply, chart=primary_chart, charts=charts, result_meta=result_meta)


def reply_recommendations():
    recommendations = []

    try:
        forecast_result = generate_forecast(7)
        if forecast_result.get("status") == "ok":
            summary = forecast_result.get("summary", {})
            trend = summary.get("trend", "stable")
            growth = summary.get("growth_percent", 0)
            highest_day = summary.get("highest_day", "N/A")

            if trend == "increasing":
                recommendations.append(
                    f"1. Prepare inventory and promotions for the upcoming demand rise. The short-term forecast is increasing by {growth:.2f}%, with the strongest day expected on {highest_day}."
                )
            elif trend == "decreasing":
                recommendations.append(
                    f"1. Review sales strategy immediately. The short-term forecast is declining by {abs(growth):.2f}%, which may require promotional action or pricing review."
                )
            else:
                recommendations.append(
                    "1. Maintain steady operational planning. The short-term forecast is relatively stable, so a balanced stock and sales approach is appropriate."
                )
    except Exception:
        pass

    try:
        churn_result = predict_churn_for_all()
        if churn_result.get("status") == "ok":
            total = churn_result.get("total_customers", 0)
            risky = churn_result.get("predicted_churn_count", 0)
            top = churn_result.get("top_10_risky_customers", [])[:3]

            churn_rate = (risky / total * 100) if total else 0
            if churn_rate >= 15 and top:
                customer_list = ", ".join([c["customer_id"] for c in top])
                recommendations.append(
                    f"2. Launch a customer retention action for high-risk users. About {churn_rate:.1f}% of customers are at risk, and the most urgent accounts include {customer_list}."
                )
            elif churn_rate > 0:
                recommendations.append(
                    f"2. Monitor customer retention closely. Around {churn_rate:.1f}% of customers are flagged as churn risk."
                )
    except Exception:
        pass

    try:
        product_result = top_products(5)
        if product_result.get("status") == "ok":
            items = product_result.get("top_products", [])
            if items:
                top_item = items[0]
                recommendations.append(
                    f"3. Prioritize your strongest product, {top_item['product_id']}, which is currently your top revenue driver at ${top_item['revenue']:,.2f}. Consider stock protection and targeted promotion."
                )
    except Exception:
        pass

    try:
        category_result = profit_by_category(10)
        if category_result.get("status") == "ok":
            categories = category_result.get("categories", [])
            if categories:
                top_category = categories[0]
                recommendations.append(
                    f"4. Focus margin strategy on {top_category['category']}, your most profitable category at ${top_category['profit']:,.2f}. This is a strong area for upselling and marketing focus."
                )
    except Exception:
        pass

    try:
        anomaly_result = detect_revenue_anomalies()
        if anomaly_result.get("status") == "ok":
            anomalies = anomaly_result.get("anomalies", [])
            if anomalies:
                example = anomalies[0]
                recommendations.append(
                    f"5. Investigate unusual sales activity on {example['date']}, where revenue showed an abnormal {example['type']}. Understanding the cause may reveal useful operational or market insight."
                )
    except Exception:
        pass

    if not recommendations:
        recommendations.append(
            "1. Your dataset is available, but I could not generate strong action recommendations right now. Please try again after refreshing the analytics modules."
        )

    chart_data = []
    for idx, _ in enumerate(recommendations[:5], start=1):
        chart_data.append({"label": f"Rec {idx}", "value": 100 - (idx - 1) * 10})

    chart = build_chart(
        chart_type="bar",
        title="Recommended Action Priorities",
        data=chart_data,
        value_label="Priority Score",
    )

    reply = "Here are the top business actions I recommend based on your current data:\n\n"
    reply += "\n\n".join(recommendations)

    return text_result(reply, chart=chart, result_meta={"recommendations": recommendations})


def reply_dashboard_summary():
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the transaction dataset right now.")

    total_revenue = 0.0
    total_orders = 0
    customers = set()

    for row in rows:
        total_revenue += parse_float(row.get("revenue"))
        customer_id = (row.get("customer_id") or "").strip()
        transaction_id = (row.get("transaction_id") or "").strip()

        if customer_id:
            customers.add(customer_id)
        if transaction_id:
            total_orders += 1

    monthly_data = compute_monthly_revenue(rows)
    latest_month = monthly_data[-1]["month"] if monthly_data else "N/A"
    latest_month_revenue = monthly_data[-1]["revenue"] if monthly_data else 0

    forecast_result = generate_forecast(7)
    forecast_total = 0
    forecast_trend = "stable"
    forecast_highest_day = "N/A"
    if forecast_result.get("status") == "ok":
        forecast_total = forecast_result.get("summary", {}).get("total_revenue", 0)
        forecast_trend = forecast_result.get("summary", {}).get("trend", "stable")
        forecast_highest_day = forecast_result.get("summary", {}).get("highest_day", "N/A")

    churn_result = predict_churn_for_all()
    churn_risk = 0
    if churn_result.get("status") == "ok":
        churn_risk = churn_result.get("predicted_churn_count", 0)

    top_product_result = top_products(5)
    top_product_id = "N/A"
    top_product_revenue = 0
    if top_product_result.get("status") == "ok" and top_product_result.get("top_products"):
        top_product_id = top_product_result["top_products"][0]["product_id"]
        top_product_revenue = top_product_result["top_products"][0]["revenue"]

    category_result = revenue_by_category(10)
    top_category = "N/A"
    top_category_revenue = 0
    if category_result.get("status") == "ok" and category_result.get("categories"):
        top_category = category_result["categories"][0]["category"]
        top_category_revenue = category_result["categories"][0]["revenue"]

    anomaly_result = detect_revenue_anomalies()
    anomaly_count = 0
    if anomaly_result.get("status") == "ok":
        anomaly_count = len(anomaly_result.get("anomalies", []))

    insight = generate_business_insight(
        "dashboard_summary",
        {
            "forecast_trend": forecast_trend,
            "churn_risk_count": churn_risk,
            "top_product": top_product_id,
            "top_category": top_category,
            "anomaly_count": anomaly_count,
        },
    )

    action_line = []
    if forecast_trend == "increasing":
        action_line.append("prepare for stronger short-term demand")
    elif forecast_trend == "decreasing":
        action_line.append("review sales or promotion strategy")

    if churn_risk > 0:
        action_line.append("watch customer retention")

    if top_product_id != "N/A":
        action_line.append(f"protect stock for {top_product_id}")

    if not action_line:
        action_line.append("continue monitoring the current performance baseline")

    reply = (
        f"Here is your business summary.\n\n"
        f"Total revenue is ${total_revenue:,.2f}, total orders are {total_orders}, and active customers are {len(customers)}. "
        f"The latest month in your dataset is {latest_month} with revenue of ${latest_month_revenue:,.2f}. "
        f"Your 7-day forecast total is ${forecast_total:,.2f} with a {forecast_trend} trend, "
        f"and the strongest forecast day is {forecast_highest_day}. "
        f"The churn model currently flags {churn_risk} customer(s) as at risk. "
        f"Your current top product is {top_product_id} with ${top_product_revenue:,.2f} revenue, "
        f"and the top category is {top_category} with ${top_category_revenue:,.2f} revenue. "
        f"I also found {anomaly_count} unusual revenue day(s) in the current dataset.\n\n"
        f"{insight}\n\n"
        f"Recommended focus now: {', '.join(action_line)}."
    )

    money_chart = build_chart(
        chart_type="bar",
        title="Business Summary - Money Metrics",
        data=[
            {"label": "Revenue", "value": round(total_revenue, 2)},
            {"label": "Latest Month", "value": round(latest_month_revenue, 2)},
            {"label": "7D Forecast", "value": round(forecast_total, 2)},
            {"label": "Top Product", "value": round(top_product_revenue, 2)},
            {"label": "Top Category", "value": round(top_category_revenue, 2)},
        ],
        value_label="Amount",
    )

    count_chart = build_chart(
        chart_type="bar",
        title="Business Summary - Count Metrics",
        data=[
            {"label": "Orders", "value": total_orders},
            {"label": "Customers", "value": len(customers)},
            {"label": "Churn Risk", "value": churn_risk},
            {"label": "Anomalies", "value": anomaly_count},
        ],
        value_label="Count",
    )

    monthly_chart = build_chart(
        chart_type="line",
        title="Business Summary - Monthly Revenue Trend",
        data=[
            {"label": item["month"], "value": item["revenue"]}
            for item in monthly_data[-12:]
        ] if monthly_data else [],
        value_label="Revenue",
    )

    charts = [money_chart, count_chart]
    if monthly_chart.get("data"):
        charts.append(monthly_chart)

    return text_result(
        reply,
        chart=money_chart,
        charts=charts,
        result_meta={
            "top_product_id": top_product_id,
            "top_category": top_category,
            "forecast_trend": forecast_trend,
            "churn_risk": churn_risk,
        },
    )


def reply_profit_by_year():
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the transaction dataset right now.")

    yearly = defaultdict(float)

    for row in rows:
        dt = parse_date(row.get("date"))
        if not dt:
            continue

        year = dt.year

        if "profit_estimate" in row and str(row.get("profit_estimate", "")).strip() != "":
            profit_value = parse_float(row.get("profit_estimate"))
        elif "profit" in row and str(row.get("profit", "")).strip() != "":
            profit_value = parse_float(row.get("profit"))
        else:
            profit_value = parse_float(row.get("revenue")) * 0.30

        yearly[year] += profit_value

    if not yearly:
        return text_result("I couldn't find yearly profit data in the current dataset.")

    sorted_years = sorted(yearly.items(), key=lambda x: x[0])
    latest_year, latest_profit = sorted_years[-1]

    chart = build_chart(
        chart_type="line",
        title="Profit by Year",
        data=[{"label": str(year), "value": round(value, 2)} for year, value in sorted_years],
        value_label="Profit",
    )

    reply = (
        f"I generated yearly profit data. The latest year is {latest_year} with estimated profit of ${latest_profit:,.2f}.\n\n"
        f"Business insight: yearly profit helps you track whether growth is translating into actual value, not just sales volume."
    )

    return text_result(reply, chart=chart, result_meta={"latest_year": latest_year})


def reply_sales_for_year(year: int):
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the transaction dataset right now.")

    total_revenue = 0.0
    total_orders = 0
    matched = 0

    for row in rows:
        dt = parse_date(row.get("date"))
        if not dt or dt.year != year:
            continue

        revenue = parse_float(row.get("revenue"))
        matched += 1
        total_revenue += revenue

        transaction_id = (row.get("transaction_id") or "").strip()
        if transaction_id:
            total_orders += 1

    if matched == 0:
        return text_result(f"I couldn't find any sales records for {year} in the current dataset.")

    insight = generate_business_insight(
        "overview",
        {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "active_customers": 0,
        },
    )

    reply = (
        f"In {year}, your dataset shows {total_orders} sales transactions "
        f"with total revenue of ${total_revenue:,.2f}.\n\n{insight}"
    )

    return text_result(reply, result_meta={"year": year})


def reply_customer_growth():
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the transaction dataset right now.")

    customers_by_year = {}

    for row in rows:
        dt = parse_date(row.get("date"))
        customer_id = (row.get("customer_id") or "").strip()

        if not dt or not customer_id:
            continue

        customers_by_year.setdefault(dt.year, set()).add(customer_id)

    if len(customers_by_year) < 2:
        return text_result("I need data across at least two years to assess customer growth.")

    years = sorted(customers_by_year.keys())
    latest_year = years[-1]
    previous_year = years[-2]

    latest_count = len(customers_by_year[latest_year])
    previous_count = len(customers_by_year[previous_year])

    growth = 0 if previous_count == 0 else ((latest_count - previous_count) / previous_count) * 100
    trend = "growing" if growth > 0 else "declining" if growth < 0 else "stable"

    insight = generate_business_insight(
        "customer_growth",
        {"growth_percent": growth},
    )

    reply = (
        f"Your customers appear to be {trend}. "
        f"In {previous_year}, you had {previous_count} active customers, and in {latest_year}, "
        f"you had {latest_count}. That is a change of {growth:.2f}%.\n\n{insight}"
    )

    return text_result(reply, result_meta={"growth_percent": growth})


def reply_analytics_overview():
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the analytics dataset right now.")

    total_revenue = 0.0
    total_orders = 0
    customers = set()
    min_date = None
    max_date = None

    for row in rows:
        dt = parse_date(row.get("date"))
        revenue = parse_float(row.get("revenue"))
        customer_id = (row.get("customer_id") or "").strip()
        transaction_id = (row.get("transaction_id") or "").strip()

        total_revenue += revenue
        if customer_id:
            customers.add(customer_id)
        if transaction_id:
            total_orders += 1

        if dt:
            if min_date is None or dt < min_date:
                min_date = dt
            if max_date is None or dt > max_date:
                max_date = dt

    insight = generate_business_insight(
        "overview",
        {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "active_customers": len(customers),
        },
    )

    reply = (
        f"Here’s your business overview. Total revenue is ${total_revenue:,.2f}, "
        f"total orders are {total_orders}, and active customers are {len(customers)}. "
        f"The available data ranges from "
        f"{min_date.strftime('%Y-%m-%d') if min_date else 'N/A'} to "
        f"{max_date.strftime('%Y-%m-%d') if max_date else 'N/A'}.\n\n{insight}"
    )

    return text_result(reply, result_meta={"total_revenue": total_revenue})


def reply_forecast(message: str):
    days = extract_forecast_days(message)
    result = generate_forecast(days)

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't generate the forecast right now."))

    forecast = result.get("forecast", [])
    summary = result.get("summary", {})
    explanation = result.get("explanation", "")

    if not forecast:
        return text_result("No forecast data was generated.")

    chart = build_chart(
        chart_type="line",
        title=f"Revenue Forecast ({days} Days)",
        data=[
            {"label": item["ds"], "value": round(float(item["yhat"]), 2)}
            for item in forecast
        ],
        value_label="Revenue",
    )

    insight = generate_business_insight(
        "forecast",
        {
            "trend": summary.get("trend", "stable"),
            "growth_percent": summary.get("growth_percent", 0),
            "highest_day": summary.get("highest_day", "N/A"),
        },
    )

    reply = (
        f"Here is your {days}-day sales forecast. "
        f"Total predicted revenue is ${summary.get('total_revenue', 0):,.2f}, "
        f"with average daily revenue of ${summary.get('avg_daily_revenue', 0):,.2f}. "
        f"The trend is {summary.get('trend', 'stable')} "
        f"({summary.get('growth_percent', 0):.2f}% over the forecast period). "
        f"The highest predicted day is {summary.get('highest_day', 'N/A')} "
        f"at ${summary.get('highest_value', 0):,.2f}, and the lowest predicted day is "
        f"{summary.get('lowest_day', 'N/A')} at ${summary.get('lowest_value', 0):,.2f}."
    )

    if explanation:
        reply += f"\n\n{explanation}"

    if insight:
        reply += f"\n\n{insight}"

    return text_result(
        reply,
        chart=chart,
        result_meta={
            "days": days,
            "trend": summary.get("trend", "stable"),
            "highest_day": summary.get("highest_day", "N/A"),
        },
    )


def reply_forecast_explanation(message: str):
    days = extract_forecast_days(message)
    result = generate_forecast(days)

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't explain the forecast right now."))

    explanation = result.get("explanation", "")
    summary = result.get("summary", {})
    forecast = result.get("forecast", [])

    chart = None
    if forecast:
        chart = build_chart(
            chart_type="line",
            title=f"Revenue Forecast ({days} Days)",
            data=[
                {"label": item["ds"], "value": round(float(item["yhat"]), 2)}
                for item in forecast
            ],
            value_label="Revenue",
        )

    insight = generate_business_insight(
        "forecast",
        {
            "trend": summary.get("trend", "stable"),
            "growth_percent": summary.get("growth_percent", 0),
            "highest_day": summary.get("highest_day", "N/A"),
        },
    )

    if explanation and insight:
        return text_result(f"{explanation}\n\n{insight}", chart=chart)

    if explanation:
        return text_result(explanation, chart=chart)

    return text_result(
        f"The {days}-day forecast shows a {summary.get('trend', 'stable')} trend "
        f"with total predicted revenue of ${summary.get('total_revenue', 0):,.2f}.\n\n{insight}",
        chart=chart,
    )


def reply_churn():
    result = predict_churn_for_all()

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't generate churn insights right now."))

    total = result["total_customers"]
    risky = result["predicted_churn_count"]
    top = result.get("top_10_risky_customers", [])[:3]

    if not top:
        return text_result(
            f"I evaluated {total} customers and found {risky} customers at churn risk, "
            f"but I couldn't identify the top risky customers right now."
        )

    top_text = ", ".join(
        [f"{c['customer_id']} ({c['churn_probability'] * 100:.1f}%)" for c in top]
    )

    chart = build_chart(
        chart_type="bar",
        title="Top Churn-Risk Customers",
        data=[
            {"label": c["customer_id"], "value": round(c["churn_probability"] * 100, 1)}
            for c in result.get("top_10_risky_customers", [])[:10]
        ],
        value_label="Churn Probability (%)",
    )

    insight = generate_business_insight(
        "churn",
        {
            "total_customers": total,
            "predicted_churn_count": risky,
        },
    )

    reply = (
        f"I evaluated {total} customers and identified {risky} as at risk of churn. "
        f"The highest-risk customers currently include {top_text}. "
        f"These predictions are based on recency, frequency, and monetary behavior.\n\n{insight}"
    )

    return text_result(
        reply,
        chart=chart,
        result_meta={"top_customer_id": top[0]["customer_id"] if top else None},
    )


def reply_category_revenue():
    result = revenue_by_category(10)

    if result.get("status") != "ok":
        return text_result("I couldn't analyze category revenue right now.")

    items = result.get("categories", [])
    if not items:
        return text_result("No category revenue data found.")

    top = items[0]

    chart = build_chart(
        chart_type="pie",
        title="Revenue by Category",
        data=result.get("chart_data", []),
        value_label="Revenue",
    )

    insight = generate_business_insight(
        "category_revenue",
        {
            "top_category": top["category"],
            "top_revenue": top["revenue"],
        },
    )

    reply = f"The highest revenue category is {top['category']} with ${top['revenue']:,.2f} in sales.\n\n{insight}"

    return text_result(reply, chart=chart, result_meta={"top_category": top["category"]})


def reply_category_profit():
    result = profit_by_category(10)

    if result.get("status") != "ok":
        return text_result("I couldn't analyze category profit right now.")

    items = result.get("categories", [])
    if not items:
        return text_result("No category profit data found.")

    top = items[0]

    chart = build_chart(
        chart_type="pie",
        title="Profit by Category",
        data=result.get("chart_data", []),
        value_label="Profit",
    )

    insight = generate_business_insight(
        "category_profit",
        {
            "top_category": top["category"],
            "top_profit": top["profit"],
        },
    )

    reply = f"The most profitable category is {top['category']} with an estimated profit of ${top['profit']:,.2f}.\n\n{insight}"

    return text_result(reply, chart=chart, result_meta={"top_category": top["category"]})


def reply_churn_explanation():
    result = predict_churn_for_all()

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't explain churn results right now."))

    total = result.get("total_customers", 0)
    risky = result.get("predicted_churn_count", 0)
    threshold = result.get("threshold", 0.35)
    top_customers = result.get("top_10_risky_customers", [])

    if not top_customers:
        return text_result(
            f"I evaluated {total} customers, but I couldn't find detailed churn-risk customers to explain."
        )

    first = top_customers[0]
    xai = first.get("xai", {})
    feature_impacts = xai.get("feature_impacts", [])
    summary = xai.get("summary", "")

    explanation_parts = [
        f"The churn model evaluated {total} customers and flagged {risky} customers above the risk threshold of {threshold}.",
        "Churn risk is based mainly on recency, frequency, and monetary behavior.",
    ]

    if summary:
        explanation_parts.append(
            f"For the highest-risk customer ({first.get('customer_id', 'N/A')}), {summary}"
        )

    if feature_impacts:
        top_features = ", ".join(
            [
                f"{item.get('feature', 'unknown')} (impact {item.get('impact', 0)})"
                for item in feature_impacts[:3]
            ]
        )
        explanation_parts.append(f"The strongest feature impacts for that customer are: {top_features}.")

    insight = generate_business_insight(
        "churn",
        {
            "total_customers": total,
            "predicted_churn_count": risky,
        },
    )

    chart = build_chart(
        chart_type="bar",
        title="Top Churn-Risk Customers",
        data=[
            {"label": c["customer_id"], "value": round(c["churn_probability"] * 100, 1)}
            for c in top_customers[:10]
        ],
        value_label="Churn Probability (%)",
    )

    return text_result(f"{' '.join(explanation_parts)}\n\n{insight}", chart=chart)


def reply_price(message: str):
    product_id = extract_product_id(message)
    if not product_id:
        return text_result("Please include a product ID, for example FUR-BO-10001798, so I can optimize the price.")

    result = recommend_price(product_id)

    if result.get("status") != "ok":
        return text_result(result.get("message", f"I couldn't optimize the price for product {product_id}."))

    action = (
        "increase" if result["recommended_price"] > result["avg_unit_price"]
        else "reduce" if result["recommended_price"] < result["avg_unit_price"]
        else "maintain"
    )

    insight = generate_business_insight("price", {"action": action})

    reply = (
        f"For product {result['product_id']}, I recommend you {action} the price. "
        f"The current average unit price is ${result['avg_unit_price']:.2f}, "
        f"and the recommended price is ${result['recommended_price']:.2f}. "
        f"The expected change is {result['expected_change_percent']:.2f}%. "
        f"Reason: {result['reason']}.\n\n{insight}"
    )

    return text_result(reply, result_meta={"product_id": result["product_id"]})


def reply_inventory(message: str):
    product_id = extract_product_id(message)
    if not product_id:
        return text_result("Please include a product ID, for example FUR-CH-10000454, so I can check inventory recommendations.")

    result = recommend_inventory(product_id)

    if result.get("status") != "ok":
        return text_result(result.get("message", f"I couldn't generate an inventory recommendation for product {product_id}."))

    urgency = (
        "restock soon"
        if result["reorder_point"] >= 40
        else "monitor stock closely"
        if result["reorder_point"] >= 20
        else "keep stock monitored at a lower urgency level"
    )

    insight = generate_business_insight("inventory", {"urgency": urgency})

    reply = (
        f"For product {result['product_id']}, the average daily demand is {result['avg_daily_demand']:.2f}. "
        f"The EOQ is {result['EOQ']:.2f}, safety stock is {result['safety_stock']:.2f}, "
        f"and reorder point is {result['reorder_point']:.2f}. "
        f"My recommendation is to {urgency}.\n\n{insight}"
    )

    return text_result(reply, result_meta={"product_id": result["product_id"]})


def reply_top_products():
    result = top_products(5)

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't analyze top-performing products right now."))

    items = result.get("top_products", [])
    if not items:
        return text_result("I couldn't find any product performance data in the current dataset.")

    top_names = ", ".join(
        [f"{item['product_id']} (${item['revenue']:,.2f})" for item in items]
    )

    top_revenue = items[0]["revenue"]
    second_revenue = items[1]["revenue"] if len(items) > 1 else 0

    insight = generate_business_insight(
        "top_products",
        {
            "top_product": items[0]["product_id"],
            "top_revenue": top_revenue,
            "second_revenue": second_revenue,
        },
    )

    chart = build_chart(
        chart_type="bar",
        title="Top Products by Revenue",
        data=result.get("chart_data", []),
        value_label="Revenue",
    )

    reply = f"Your top 5 highest-performing products by revenue are {top_names}.\n\n{insight}"

    return text_result(reply, chart=chart, result_meta={"top_product_id": items[0]["product_id"]})


def reply_top_profitable_products():
    result = top_profitable_products(5)

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't analyze product profitability right now."))

    items = result.get("top_profitable_products", [])
    if not items:
        return text_result("I couldn't find any product profit data in the current dataset.")

    top_names = ", ".join(
        [f"{item['product_id']} (${item['profit_estimate']:,.2f})" for item in items]
    )

    insight = generate_business_insight(
        "product_profit",
        {
            "top_product": items[0]["product_id"],
            "top_profit": items[0]["profit_estimate"],
        },
    )

    chart = build_chart(
        chart_type="bar",
        title="Top Products by Profit Estimate",
        data=result.get("chart_data", []),
        value_label="Profit Estimate",
    )

    reply = f"Your top 5 most profitable products are {top_names}.\n\n{insight}"

    return text_result(reply, chart=chart, result_meta={"top_product_id": items[0]["product_id"]})


def reply_sales_trend_by_year():
    result = sales_by_year()

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't analyze yearly sales trends right now."))

    items = result.get("sales_by_year", [])
    if not items:
        return text_result("I couldn't find yearly sales data in the current dataset.")

    latest = items[-1]
    earliest = items[0]

    insight = generate_business_insight(
        "sales_by_year",
        {
            "earliest_year": earliest["year"],
            "latest_year": latest["year"],
            "earliest_revenue": earliest["revenue"],
            "latest_revenue": latest["revenue"],
        },
    )

    chart = build_chart(
        chart_type="line",
        title="Sales by Year",
        data=result.get("chart_data", []),
        value_label="Revenue",
    )

    reply = (
        f"Your yearly sales trend is available from {earliest['year']} to {latest['year']}. "
        f"In {latest['year']}, revenue was ${latest['revenue']:,.2f}, with {latest['orders']} orders "
        f"and {latest['active_customers']} active customers.\n\n{insight}"
    )

    return text_result(reply, chart=chart, result_meta={"latest_year": latest["year"]})


def reply_compare_this_year_vs_last_year():
    result = sales_by_year()

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't compare yearly sales right now."))

    items = result.get("sales_by_year", [])
    if len(items) < 2:
        return text_result("I need at least two years of sales data to compare this year versus last year.")

    latest = items[-1]
    previous = items[-2]

    prev_revenue = previous["revenue"]
    latest_revenue = latest["revenue"]
    revenue_change = ((latest_revenue - prev_revenue) / prev_revenue * 100) if prev_revenue > 0 else 0.0

    prev_orders = previous["orders"]
    latest_orders = latest["orders"]
    order_change = ((latest_orders - prev_orders) / prev_orders * 100) if prev_orders > 0 else 0.0

    prev_customers = previous["active_customers"]
    latest_customers = latest["active_customers"]
    customer_change = ((latest_customers - prev_customers) / prev_customers * 100) if prev_customers > 0 else 0.0

    chart = build_chart(
        chart_type="bar",
        title=f"{previous['year']} vs {latest['year']} Revenue Comparison",
        data=[
            {"label": str(previous["year"]), "value": round(previous["revenue"], 2)},
            {"label": str(latest["year"]), "value": round(latest["revenue"], 2)},
        ],
        value_label="Revenue",
    )

    reply = (
        f"Comparing {latest['year']} with {previous['year']}, revenue "
        f"{'increased' if revenue_change > 0 else 'decreased' if revenue_change < 0 else 'stayed flat'} by "
        f"{abs(revenue_change):.2f}%. Revenue moved from ${previous['revenue']:,.2f} "
        f"to ${latest['revenue']:,.2f}. Orders changed by {order_change:.2f}% and "
        f"active customers changed by {customer_change:.2f}%."
    )

    if revenue_change > 0 and customer_change > 0:
        reply += "\n\nBusiness insight: both revenue and active customers increased, which suggests broad business improvement rather than one-off sales spikes."
    elif revenue_change > 0 and customer_change <= 0:
        reply += "\n\nBusiness insight: revenue improved even without customer growth, which may indicate stronger order value or better monetization."
    elif revenue_change < 0 and customer_change < 0:
        reply += "\n\nBusiness insight: both revenue and customer count declined, which suggests pressure on both acquisition and retention."
    else:
        reply += "\n\nBusiness insight: the year-over-year picture is mixed, so it would help to drill down into products, categories, or customer segments next."

    return text_result(reply, chart=chart)


def reply_compare_category_revenue():
    result = revenue_by_category(10)

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't compare category revenue right now."))

    items = result.get("categories", [])
    if len(items) < 2:
        return text_result("I need at least two categories to compare revenue by category.")

    top = items[0]
    second = items[1]

    gap = ((top["revenue"] - second["revenue"]) / second["revenue"] * 100) if second["revenue"] > 0 else 0.0

    chart = build_chart(
        chart_type="bar",
        title="Category Revenue Comparison",
        data=result.get("chart_data", []),
        value_label="Revenue",
    )

    reply = (
        f"The top revenue category is {top['category']} at ${top['revenue']:,.2f}, "
        f"followed by {second['category']} at ${second['revenue']:,.2f}. "
        f"That means the leading category is ahead by {gap:.2f}%."
    )

    if gap >= 20:
        reply += "\n\nBusiness insight: category revenue is concentrated in one leading segment, which can be an opportunity for focus but also a dependency risk."
    else:
        reply += "\n\nBusiness insight: category revenue is relatively balanced, which suggests your business is not overly dependent on a single category."

    return text_result(reply, chart=chart, result_meta={"top_category": top["category"]})


def reply_compare_category_profit():
    result = profit_by_category(10)

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't compare category profit right now."))

    items = result.get("categories", [])
    if len(items) < 2:
        return text_result("I need at least two categories to compare profit by category.")

    top = items[0]
    second = items[1]

    gap = ((top["profit"] - second["profit"]) / second["profit"] * 100) if second["profit"] > 0 else 0.0

    chart = build_chart(
        chart_type="bar",
        title="Category Profit Comparison",
        data=result.get("chart_data", []),
        value_label="Profit",
    )

    reply = (
        f"The most profitable category is {top['category']} at ${top['profit']:,.2f}, "
        f"followed by {second['category']} at ${second['profit']:,.2f}. "
        f"The profit gap between them is {gap:.2f}%."
    )

    if gap >= 20:
        reply += "\n\nBusiness insight: profitability is led by one category, which suggests that margin performance may be uneven across your portfolio."
    else:
        reply += "\n\nBusiness insight: profitability appears relatively balanced across top categories."

    return text_result(reply, chart=chart, result_meta={"top_category": top["category"]})


def reply_compare_top_products():
    result = top_products(5)

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't compare top products right now."))

    items = result.get("top_products", [])
    if len(items) < 2:
        return text_result("I need at least two products to compare top-product performance.")

    top = items[0]
    second = items[1]

    gap = ((top["revenue"] - second["revenue"]) / second["revenue"] * 100) if second["revenue"] > 0 else 0.0

    chart = build_chart(
        chart_type="bar",
        title="Top Product Comparison",
        data=result.get("chart_data", []),
        value_label="Revenue",
    )

    reply = (
        f"Your best-performing product is {top['product_id']} with ${top['revenue']:,.2f} revenue, "
        f"followed by {second['product_id']} with ${second['revenue']:,.2f}. "
        f"The leading product is ahead by {gap:.2f}%."
    )

    if gap >= 20:
        reply += "\n\nBusiness insight: one product clearly leads your revenue mix, which may justify extra stock attention, pricing review, or promotion."
    else:
        reply += "\n\nBusiness insight: your top products are performing fairly closely, which suggests a healthier spread of demand across products."

    return text_result(reply, chart=chart, result_meta={"top_product_id": top["product_id"]})


def reply_detect_revenue_anomalies():
    result = detect_revenue_anomalies()

    if result.get("status") != "ok":
        return text_result(result.get("message", "I couldn't detect anomalies right now."))

    anomalies = result.get("anomalies", [])
    daily_data = result.get("daily_data", [])

    chart = build_chart(
        chart_type="line",
        title="Daily Revenue with Anomalies",
        data=[
            {"label": item["date"], "value": item["revenue"]}
            for item in daily_data[-30:]
        ],
        value_label="Revenue",
    )

    if not anomalies:
        insight = generate_business_insight(
            "anomaly",
            {"anomaly_count": 0, "spike_count": 0, "drop_count": 0},
        )
        return text_result(
            f"I did not detect any major abnormal revenue spikes or drops using the current anomaly threshold. "
            f"The average daily revenue is ${result.get('mean', 0):,.2f} with a standard deviation of "
            f"${result.get('std_dev', 0):,.2f}.\n\n{insight}",
            chart=chart,
            result_meta={"anomaly_count": 0},
        )

    spike_count = len([a for a in anomalies if a["type"] == "spike"])
    drop_count = len([a for a in anomalies if a["type"] == "drop"])

    top_anomalies = anomalies[:5]
    anomaly_text = ", ".join(
        [f"{a['date']} ({a['type']}, ${a['revenue']:,.2f})" for a in top_anomalies]
    )

    insight = generate_business_insight(
        "anomaly",
        {
            "anomaly_count": len(anomalies),
            "spike_count": spike_count,
            "drop_count": drop_count,
        },
    )

    reply = (
        f"I detected {len(anomalies)} unusual revenue day(s). "
        f"Examples include {anomaly_text}. "
        f"The baseline daily average is ${result.get('mean', 0):,.2f} with a standard deviation of "
        f"${result.get('std_dev', 0):,.2f}.\n\n{insight}"
    )

    return text_result(reply, chart=chart, result_meta={"anomaly_count": len(anomalies)})


def reply_monthly_revenue_overview():
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the transaction dataset right now.")

    monthly_data = compute_monthly_revenue(rows)
    if not monthly_data:
        return text_result("I couldn't find monthly revenue data in the current dataset.")

    latest = monthly_data[-1]
    previous = monthly_data[-2] if len(monthly_data) > 1 else None

    direction = "stable"
    if previous:
        if latest["revenue"] > previous["revenue"]:
            direction = "up"
        elif latest["revenue"] < previous["revenue"]:
            direction = "down"

    insight = generate_business_insight("monthly_query", {"direction": direction})

    chart = build_chart(
        chart_type="line",
        title="Monthly Revenue",
        data=[{"label": item["month"], "value": item["revenue"]} for item in monthly_data],
        value_label="Revenue",
    )

    reply = (
        f"I found {len(monthly_data)} month(s) of revenue data. "
        f"The latest month is {latest['month']} with revenue of ${latest['revenue']:,.2f}."
    )

    if previous:
        change = ((latest["revenue"] - previous["revenue"]) / previous["revenue"] * 100) if previous["revenue"] > 0 else 0
        reply += f" Compared with {previous['month']}, the change is {change:.2f}%."

    reply += f"\n\n{insight}"
    return text_result(reply, chart=chart)


def reply_best_month():
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the transaction dataset right now.")

    monthly_data = compute_monthly_revenue(rows)
    if not monthly_data:
        return text_result("I couldn't find monthly revenue data in the current dataset.")

    best = max(monthly_data, key=lambda x: x["revenue"])

    chart = build_chart(
        chart_type="bar",
        title="Monthly Revenue",
        data=[{"label": item["month"], "value": item["revenue"]} for item in monthly_data],
        value_label="Revenue",
    )

    return text_result(
        f"Your best month was {best['month']} with revenue of ${best['revenue']:,.2f}.\n\n"
        f"Business insight: this month represents your strongest monthly sales point in the dataset, "
        f"so it may be useful to study what drove performance during that period.",
        chart=chart,
    )


def reply_worst_month():
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the transaction dataset right now.")

    monthly_data = compute_monthly_revenue(rows)
    if not monthly_data:
        return text_result("I couldn't find monthly revenue data in the current dataset.")

    worst = min(monthly_data, key=lambda x: x["revenue"])

    chart = build_chart(
        chart_type="bar",
        title="Monthly Revenue",
        data=[{"label": item["month"], "value": item["revenue"]} for item in monthly_data],
        value_label="Revenue",
    )

    return text_result(
        f"Your worst month was {worst['month']} with revenue of ${worst['revenue']:,.2f}.\n\n"
        f"Business insight: this month is the weakest point in your monthly performance and may be worth investigating "
        f"for demand, customer, or seasonal issues.",
        chart=chart,
    )


def reply_revenue_last_month():
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the transaction dataset right now.")

    monthly_data = compute_monthly_revenue(rows)
    if not monthly_data:
        return text_result("I couldn't find monthly revenue data in the current dataset.")

    if len(monthly_data) < 2:
        return text_result("I need at least two months of data to answer revenue for last month.")

    last_month = monthly_data[-2]
    latest = monthly_data[-1]
    direction = "up" if latest["revenue"] > last_month["revenue"] else "down" if latest["revenue"] < last_month["revenue"] else "stable"
    insight = generate_business_insight("monthly_query", {"direction": direction})

    chart = build_chart(
        chart_type="bar",
        title="Recent Monthly Revenue",
        data=[
            {"label": last_month["month"], "value": last_month["revenue"]},
            {"label": latest["month"], "value": latest["revenue"]},
        ],
        value_label="Revenue",
    )

    return text_result(
        f"Revenue for last month ({last_month['month']}) was ${last_month['revenue']:,.2f}.\n\n{insight}",
        chart=chart,
    )


def reply_revenue_this_year():
    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the transaction dataset right now.")

    yearly = defaultdict(float)
    for row in rows:
        dt = parse_date(row.get("date"))
        if not dt:
            continue
        yearly[dt.year] += parse_float(row.get("revenue"))

    if not yearly:
        return text_result("I couldn't find yearly revenue data in the current dataset.")

    latest_year = max(yearly.keys())
    total = yearly[latest_year]
    previous_year = latest_year - 1 if (latest_year - 1) in yearly else None

    reply = f"Revenue for {latest_year} is ${total:,.2f}."
    if previous_year is not None and yearly[previous_year] > 0:
        change = ((total - yearly[previous_year]) / yearly[previous_year]) * 100
        reply += f" Compared with {previous_year}, the change is {change:.2f}%."

    chart = build_chart(
        chart_type="bar",
        title="Revenue by Year",
        data=[{"label": str(year), "value": round(value, 2)} for year, value in sorted(yearly.items())],
        value_label="Revenue",
    )

    reply += "\n\nBusiness insight: this gives a current-year revenue checkpoint that is useful for tracking annual performance."
    return text_result(reply, chart=chart)


def reply_product_drilldown(message: str):
    product_id = extract_product_id(message)
    if not product_id:
        return text_result(
            "Please include a product ID, for example FUR-BO-10001798, so I can analyze that product."
        )

    rows = load_rows()
    if rows is None:
        return text_result("I couldn't access the transaction dataset right now.")

    matched = []
    for row in rows:
        row_product_id = (row.get("product_id") or "").strip().upper()
        if row_product_id == product_id:
            matched.append(row)

    if not matched:
        return text_result(f"I couldn't find product {product_id} in the current dataset.")

    total_revenue = 0.0
    total_qty = 0.0
    transactions = 0
    profits = 0.0
    dates = []
    monthly = defaultdict(float)

    for row in matched:
        revenue = parse_float(row.get("revenue"))
        qty = parse_float(row.get("quantity"))
        if qty == 0:
            qty = 1.0

        if "profit_estimate" in row and str(row.get("profit_estimate", "")).strip() != "":
            profit_value = parse_float(row.get("profit_estimate"))
        elif "profit" in row and str(row.get("profit", "")).strip() != "":
            profit_value = parse_float(row.get("profit"))
        else:
            profit_value = revenue * 0.30

        dt = parse_date(row.get("date"))

        total_revenue += revenue
        total_qty += qty
        profits += profit_value
        transactions += 1

        if dt:
            dates.append(dt)
            monthly[dt.strftime("%Y-%m")] += revenue

    avg_price = total_revenue / total_qty if total_qty > 0 else 0.0
    avg_revenue_per_txn = total_revenue / transactions if transactions > 0 else 0.0
    first_seen = min(dates).strftime("%Y-%m-%d") if dates else "N/A"
    last_seen = max(dates).strftime("%Y-%m-%d") if dates else "N/A"

    price_result = recommend_price(product_id)
    inventory_result = recommend_inventory(product_id)

    price_text = "No pricing recommendation available."
    if price_result.get("status") == "ok":
        price_action = (
            "increase"
            if price_result["recommended_price"] > price_result["avg_unit_price"]
            else "reduce"
            if price_result["recommended_price"] < price_result["avg_unit_price"]
            else "maintain"
        )
        price_text = (
            f"Pricing recommendation: {price_action} price from "
            f"${price_result['avg_unit_price']:.2f} toward ${price_result['recommended_price']:.2f}."
        )

    inventory_text = "No inventory recommendation available."
    if inventory_result.get("status") == "ok":
        inventory_text = (
            f"Inventory recommendation: EOQ {inventory_result['EOQ']:.2f}, "
            f"safety stock {inventory_result['safety_stock']:.2f}, reorder point {inventory_result['reorder_point']:.2f}."
        )

    insight = generate_business_insight(
        "product_drilldown",
        {
            "revenue": total_revenue,
            "transactions": transactions,
            "avg_price": avg_price,
            "total_qty": total_qty,
        },
    )

    revenue_chart = build_chart(
        chart_type="line",
        title=f"{product_id} - Revenue by Month",
        data=[
            {"label": month, "value": round(value, 2)}
            for month, value in sorted(monthly.items(), key=lambda x: x[0])
        ],
        value_label="Revenue",
    )

    mix_chart = build_chart(
        chart_type="bar",
        title=f"{product_id} - Product Metrics",
        data=[
            {"label": "Revenue", "value": round(total_revenue, 2)},
            {"label": "Profit", "value": round(profits, 2)},
            {"label": "Quantity", "value": round(total_qty, 2)},
            {"label": "Transactions", "value": transactions},
            {"label": "Avg Price", "value": round(avg_price, 2)},
        ],
        value_label="Value",
    )

    reply = (
        f"Here is the drill-down analysis for product {product_id}. "
        f"Total revenue is ${total_revenue:,.2f}, estimated profit is ${profits:,.2f}, "
        f"total quantity is {total_qty:,.2f}, and transactions are {transactions}. "
        f"Average realized unit price is ${avg_price:,.2f}, and average revenue per transaction is "
        f"${avg_revenue_per_txn:,.2f}. The product appears in the dataset from {first_seen} to {last_seen}.\n\n"
        f"{price_text}\n\n{inventory_text}\n\n{insight}"
    )

    return text_result(
        reply,
        chart=revenue_chart,
        charts=[revenue_chart, mix_chart],
        result_meta={"product_id": product_id},
    )


def regenerate_chart_from_memory(memory, requested_type=None):
    last_intent = memory.get("last_intent")
    last_entities = memory.get("last_entities", {})

    if last_intent == "sales_by_year":
        result = reply_sales_trend_by_year()
    elif last_intent == "product_profit":
        result = reply_top_profitable_products()
    elif last_intent == "top_products":
        result = reply_top_products()
    elif last_intent == "category_revenue":
        result = reply_category_revenue()
    elif last_intent == "category_profit":
        result = reply_category_profit()
    elif last_intent == "forecast":
        days = memory.get("last_result_meta", {}).get("days", 7)
        result = reply_forecast(f"forecast for next {days} days")
    elif last_intent == "monthly_revenue":
        result = reply_monthly_revenue_overview()
    elif last_intent == "best_month":
        result = reply_best_month()
    elif last_intent == "worst_month":
        result = reply_worst_month()
    elif last_intent == "revenue_last_month":
        result = reply_revenue_last_month()
    elif last_intent == "revenue_this_year":
        result = reply_revenue_this_year()
    elif last_intent == "anomaly":
        result = reply_detect_revenue_anomalies()
    elif last_intent == "compare_years":
        result = reply_compare_this_year_vs_last_year()
    elif last_intent == "compare_category_revenue":
        result = reply_compare_category_revenue()
    elif last_intent == "compare_category_profit":
        result = reply_compare_category_profit()
    elif last_intent == "compare_top_products":
        result = reply_compare_top_products()
    elif last_intent == "profit_by_year":
        result = reply_profit_by_year()
    elif last_intent == "dashboard_summary":
        result = reply_dashboard_summary()
    elif last_intent == "strategic_analysis":
        result = reply_strategic_analysis()
    elif last_intent == "auto_business_insights":
        result = reply_auto_business_insights()
    elif last_intent == "product_priority":
        result = reply_product_priority()
    elif last_intent == "product_drilldown":
        product_id = last_entities.get("product_id") or memory.get("last_result_meta", {}).get("product_id")
        if product_id:
            result = reply_product_drilldown(f"analyze product {product_id}")
        else:
            return text_result("I need a product ID first before I can regenerate that chart.")
    elif last_intent == "sales_for_year":
        year = last_entities.get("year") or memory.get("last_result_meta", {}).get("year")
        if year:
            result = reply_sales_for_year(year)
        else:
            return text_result("I need a year first before I can generate that chart.")
    else:
        return text_result("Please ask about a dataset topic first, then I can generate the correct chart for it.")

    if requested_type:
        if result.get("chart"):
            result["chart"] = convert_chart_type(result["chart"], requested_type)
        if result.get("charts"):
            result["charts"] = convert_charts_type(result["charts"], requested_type)

    return result


def reply_followup(message: str, memory: dict):
    msg = message.lower().strip()
    requested_chart_type = extract_requested_chart_type(message)

    if requested_chart_type:
        return regenerate_chart_from_memory(memory, requested_type=requested_chart_type)

    if any(phrase in msg for phrase in ["show me a chart", "show chart", "visualize that", "visualize it", "generate chart"]):
        return regenerate_chart_from_memory(memory)

    if any(phrase in msg for phrase in ["tell me more", "go deeper", "explain that", "what does that mean"]):
        if memory.get("last_chart"):
            return explain_chart_with_llm(message, memory["last_chart"])
        return text_result(build_followup_context_reply(memory))

    if any(phrase in msg for phrase in ["what about the top one", "what about the top product", "analyze the top one", "analyze that product", "why that one", "why this product"]):
        top_product_id = memory.get("last_result_meta", {}).get("top_product_id")
        if top_product_id:
            return reply_product_drilldown(f"analyze product {top_product_id}")
        return text_result("I don't have a top product saved from the previous result yet.")

    if any(phrase in msg for phrase in ["what about that category", "analyze that category"]):
        top_category = memory.get("last_result_meta", {}).get("top_category")
        if top_category:
            return text_result(
                f"The last main category I identified was {top_category}. "
                f"You can ask me things like 'show revenue by category' or 'show profit by category' to analyze it further."
            )
        return text_result("I don't have a category saved from the previous result yet.")

    if any(phrase in msg for phrase in ["why is that a risk", "why is that important"]):
        last_intent = memory.get("last_intent")
        if last_intent == "strategic_analysis":
            issues = memory.get("last_result_meta", {}).get("issues", [])
            opportunities = memory.get("last_result_meta", {}).get("opportunities", [])
            parts = []
            if issues:
                parts.append(f"The main risk from the last analysis was: {issues[0]}")
            if opportunities:
                parts.append(f"The main opportunity from the last analysis was: {opportunities[0]}")
            if parts:
                parts.append("This matters because it directly affects revenue stability, growth potential, or customer retention.")
                return text_result("\n\n".join(parts))
        return text_result("I need a strategic analysis first before I can explain that risk or opportunity.")

    return text_result(build_followup_context_reply(memory))


def build_business_context():
    parts = []

    try:
        parts.append(f"Analytics Overview: {reply_analytics_overview()['reply']}")
    except Exception:
        pass

    try:
        parts.append(f"Forecast Insight: {reply_forecast('forecast for next 7 days')['reply']}")
    except Exception:
        pass

    try:
        parts.append(f"Churn Insight: {reply_churn()['reply']}")
    except Exception:
        pass

    return "\n".join(parts)


def infer_intent(message: str, memory: dict):
    msg = message.lower().strip()
    product_id = extract_product_id(message)

    if is_followup_message(message) and memory.get("last_intent"):
        return "followup"

    if any(
        phrase in msg
        for phrase in [
            "which product should i prioritize",
            "which product should i push",
            "what product deserves focus",
            "best product to promote",
            "best product to prioritize",
            "priority product",
            "product priority",
            "which product has the best opportunity",
        ]
    ):
        return "product_priority"

    if product_id and any(
        phrase in msg
        for phrase in [
            "analyze",
            "details",
            "drill",
            "worth",
            "promote",
            "product",
            "this item",
        ]
    ):
        return "product_drilldown"

    if any(
        phrase in msg
        for phrase in [
            "dashboard mode",
            "dashboard summary",
            "summarize my dashboard",
            "overall dashboard",
            "summarize my business",
            "business summary",
            "overall business summary",
            "give me a business summary",
            "summarize the business",
            "business overview summary",
            "full business summary",
        ]
    ):
        return "dashboard_summary"

    if any(
        phrase in msg
        for phrase in [
            "what should i focus on",
            "biggest problem",
            "main problem",
            "where should i focus",
            "biggest risk",
            "business risk",
            "strategic analysis",
            "business strategy",
        ]
    ):
        return "strategic_analysis"

    if any(
        phrase in msg
        for phrase in [
            "automatic insights",
            "auto insights",
            "key insights",
            "what stands out",
            "business insights",
            "insights summary",
            "give me insights",
            "what are my key insights",
        ]
    ):
        return "auto_business_insights"

    if any(
        phrase in msg
        for phrase in [
            "recommendation",
            "recommendations",
            "what should i do",
            "what should i do next",
            "how can i improve",
            "improve my business",
            "action plan",
            "top priority",
        ]
    ):
        return "recommendations"

    if any(
        phrase in msg
        for phrase in [
            "how is my business performing",
            "how is my business doing",
            "overall performance",
            "business health",
            "performance summary",
        ]
    ):
        return "overview"

    if any(
        phrase in msg
        for phrase in [
            "customer problem",
            "retention issue",
            "losing customers",
        ]
    ):
        return "churn"

    if any(
        phrase in msg
        for phrase in [
            "future performance",
            "next few days",
            "upcoming sales",
            "short term outlook",
        ]
    ):
        return "forecast"

    if msg in ["generate me a chart", "generate a chart", "show me a chart", "make a chart", "show chart"]:
        return "regenerate_chart"

    if extract_requested_chart_type(message):
        chart_type = extract_requested_chart_type(message)
        if chart_type == "line":
            return "line_chart"
        if chart_type == "bar":
            return "bar_chart"
        if chart_type == "pie":
            return "pie_chart"

    if msg in ["explain this", "explain that", "what does that mean"]:
        return "explain_previous"

    if any(
        phrase in msg
        for phrase in [
            "monthly revenue",
            "revenue by month",
            "month by month revenue",
        ]
    ):
        return "monthly_revenue"

    if any(
        phrase in msg
        for phrase in [
            "best month",
            "highest month",
            "top month",
        ]
    ):
        return "best_month"

    if any(
        phrase in msg
        for phrase in [
            "worst month",
            "lowest month",
            "weakest month",
        ]
    ):
        return "worst_month"

    if any(
        phrase in msg
        for phrase in [
            "revenue last month",
            "how much revenue last month",
        ]
    ):
        return "revenue_last_month"

    if any(
        phrase in msg
        for phrase in [
            "revenue this year",
            "how much revenue this year",
        ]
    ):
        return "revenue_this_year"

    if any(
        phrase in msg
        for phrase in [
            "anomaly",
            "anomalies",
            "unusual sales",
            "unusual revenue",
            "abnormal revenue",
            "revenue spikes",
        ]
    ):
        return "anomaly"

    if any(
        phrase in msg
        for phrase in [
            "compare this year vs last year",
            "year over year",
            "this year vs last year",
        ]
    ):
        return "compare_years"

    if any(
        phrase in msg
        for phrase in [
            "compare revenue by category",
            "category revenue comparison",
        ]
    ):
        return "compare_category_revenue"

    if any(
        phrase in msg
        for phrase in [
            "compare profit by category",
            "category profit comparison",
        ]
    ):
        return "compare_category_profit"

    if any(
        phrase in msg
        for phrase in [
            "compare top products",
            "compare products",
            "product comparison",
        ]
    ):
        return "compare_top_products"

    if any(
        phrase in msg
        for phrase in [
            "category revenue",
            "revenue by category",
            "best category",
            "top category",
        ]
    ):
        return "category_revenue"

    if any(
        phrase in msg
        for phrase in [
            "category profit",
            "profit by category",
            "most profitable category",
        ]
    ):
        return "category_profit"

    if any(
        phrase in msg
        for phrase in [
            "explain this chart",
            "explain the chart",
            "what does this chart mean",
            "summarize this chart",
        ]
    ):
        return "explain_chart"

    if any(
        phrase in msg
        for phrase in [
            "explain the forecast",
            "forecast explanation",
            "forecast trend",
        ]
    ):
        return "forecast_explanation"

    if any(
        phrase in msg
        for phrase in [
            "explain churn",
            "churn explanation",
            "why are these customers at risk",
        ]
    ):
        return "churn_explanation"

    if any(
        phrase in msg
        for phrase in [
            "most profitable products",
            "top profitable products",
            "highest profit products",
            "profit chart",
        ]
    ):
        return "product_profit"

    if any(
        phrase in msg
        for phrase in [
            "top products",
            "highest performing products",
            "best products",
            "top performing products",
            "best selling products",
            "product performance",
        ]
    ):
        return "top_products"

    if any(
        phrase in msg
        for phrase in [
            "profit by year",
            "yearly profit",
            "profit trend by year",
        ]
    ):
        return "profit_by_year"

    if any(
        phrase in msg
        for phrase in [
            "sales by year",
            "year trend",
            "yearly trend",
            "revenue by year",
            "sales trend by year",
        ]
    ):
        return "sales_by_year"

    if extract_year(message) and any(word in msg for word in ["sales", "revenue", "orders"]):
        return "sales_for_year"

    if any(
        phrase in msg
        for phrase in [
            "customers growing",
            "customer growth",
            "customer base growing",
            "active customers growing",
        ]
    ):
        return "customer_growth"

    if any(
        phrase in msg
        for phrase in [
            "analytics",
            "overview",
            "summary",
            "dashboard",
            "kpi",
            "business overview",
            "show my performance",
        ]
    ):
        return "overview"

    if any(
        phrase in msg
        for phrase in [
            "forecast",
            "predict",
            "prediction",
            "next week",
            "next 7 days",
            "next 2 weeks",
            "30 days forecast",
            "future sales",
            "future revenue",
            "sales forecast",
            "revenue forecast",
        ]
    ):
        return "forecast"

    if any(
        phrase in msg
        for phrase in [
            "churn",
            "at risk",
            "risk customers",
            "likely to leave",
            "customer risk",
            "retention risk",
        ]
    ):
        return "churn"

    if any(
        phrase in msg
        for phrase in [
            "price",
            "pricing",
            "optimize price",
            "recommended price",
            "what price should i use",
            "price recommendation",
        ]
    ):
        return "price"

    if any(
        phrase in msg
        for phrase in [
            "inventory",
            "restock",
            "reorder",
            "stock",
            "eoq",
            "safety stock",
            "reorder point",
        ]
    ):
        return "inventory"

    if product_id:
        return "product_drilldown"

    previous_intent = memory.get("last_intent")
    if previous_intent and any(
        phrase in msg
        for phrase in [
            "show more",
            "more details",
            "go deeper",
            "analyze this more",
        ]
    ):
        return "followup"

    return "fallback"


def handle_intent(intent: str, message: str, session_id: str, memory: dict):
    year = extract_year(message)
    product_id = extract_product_id(message)

    if intent == "followup":
        result = reply_followup(message, memory)
        update_session_memory(
            session_id,
            chart=result.get("chart"),
            charts=result.get("charts"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "product_priority":
        result = reply_product_priority()
        update_session_memory(
            session_id,
            intent="product_priority",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "dashboard_summary":
        result = reply_dashboard_summary()
        update_session_memory(
            session_id,
            intent="dashboard_summary",
            charts=result.get("charts"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "strategic_analysis":
        result = reply_strategic_analysis()
        update_session_memory(
            session_id,
            intent="strategic_analysis",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "auto_business_insights":
        result = reply_auto_business_insights()
        update_session_memory(
            session_id,
            intent="auto_business_insights",
            charts=result.get("charts"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "product_drilldown":
        result = reply_product_drilldown(message)
        update_session_memory(
            session_id,
            intent="product_drilldown",
            charts=result.get("charts"),
            entities={"product_id": product_id or result.get("result_meta", {}).get("product_id")},
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "profit_by_year":
        result = reply_profit_by_year()
        update_session_memory(
            session_id,
            intent="profit_by_year",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "regenerate_chart":
        result = regenerate_chart_from_memory(memory)
        update_session_memory(
            session_id,
            chart=result.get("chart"),
            charts=result.get("charts"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "line_chart":
        result = regenerate_chart_from_memory(memory, requested_type="line")
        update_session_memory(
            session_id,
            chart=result.get("chart"),
            charts=result.get("charts"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "bar_chart":
        result = regenerate_chart_from_memory(memory, requested_type="bar")
        update_session_memory(
            session_id,
            chart=result.get("chart"),
            charts=result.get("charts"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "pie_chart":
        result = regenerate_chart_from_memory(memory, requested_type="pie")
        update_session_memory(
            session_id,
            chart=result.get("chart"),
            charts=result.get("charts"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "explain_previous":
        if memory.get("last_chart"):
            result = explain_chart_with_llm(message, memory["last_chart"])
            update_session_memory(session_id, reply=result.get("reply"))
            return result
        if memory.get("last_intent") == "forecast":
            result = reply_forecast_explanation("forecast explanation")
            update_session_memory(session_id, reply=result.get("reply"))
            return result
        if memory.get("last_intent") == "churn":
            result = reply_churn_explanation()
            update_session_memory(session_id, reply=result.get("reply"))
            return result
        return text_result("Please ask about a chart or analysis first, and then I can explain it.")

    if intent == "recommendations":
        result = reply_recommendations()
        update_session_memory(
            session_id,
            intent="recommendations",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "monthly_revenue":
        result = reply_monthly_revenue_overview()
        update_session_memory(session_id, intent="monthly_revenue", chart=result.get("chart"), reply=result.get("reply"))
        return result

    if intent == "best_month":
        result = reply_best_month()
        update_session_memory(session_id, intent="best_month", chart=result.get("chart"), reply=result.get("reply"))
        return result

    if intent == "worst_month":
        result = reply_worst_month()
        update_session_memory(session_id, intent="worst_month", chart=result.get("chart"), reply=result.get("reply"))
        return result

    if intent == "revenue_last_month":
        result = reply_revenue_last_month()
        update_session_memory(session_id, intent="revenue_last_month", chart=result.get("chart"), reply=result.get("reply"))
        return result

    if intent == "revenue_this_year":
        result = reply_revenue_this_year()
        update_session_memory(session_id, intent="revenue_this_year", chart=result.get("chart"), reply=result.get("reply"))
        return result

    if intent == "anomaly":
        result = reply_detect_revenue_anomalies()
        update_session_memory(
            session_id,
            intent="anomaly",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "compare_years":
        result = reply_compare_this_year_vs_last_year()
        update_session_memory(session_id, intent="compare_years", chart=result.get("chart"), reply=result.get("reply"))
        return result

    if intent == "compare_category_revenue":
        result = reply_compare_category_revenue()
        update_session_memory(
            session_id,
            intent="compare_category_revenue",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "compare_category_profit":
        result = reply_compare_category_profit()
        update_session_memory(
            session_id,
            intent="compare_category_profit",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "compare_top_products":
        result = reply_compare_top_products()
        update_session_memory(
            session_id,
            intent="compare_top_products",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "category_revenue":
        result = reply_category_revenue()
        update_session_memory(
            session_id,
            intent="category_revenue",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "category_profit":
        result = reply_category_profit()
        update_session_memory(
            session_id,
            intent="category_profit",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "explain_chart":
        chart_to_use = memory.get("last_chart")
        if chart_to_use:
            result = explain_chart_with_llm(message, chart_to_use)
            update_session_memory(session_id, reply=result.get("reply"))
            return result
        return text_result("Please generate a chart first, then I can explain it.")

    if intent == "forecast_explanation":
        result = reply_forecast_explanation(message)
        update_session_memory(session_id, intent="forecast", chart=result.get("chart"), reply=result.get("reply"))
        return result

    if intent == "churn_explanation":
        result = reply_churn_explanation()
        update_session_memory(session_id, intent="churn", chart=result.get("chart"), reply=result.get("reply"))
        return result

    if intent == "product_profit":
        result = reply_top_profitable_products()
        update_session_memory(
            session_id,
            intent="product_profit",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "top_products":
        result = reply_top_products()
        update_session_memory(
            session_id,
            intent="top_products",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "sales_by_year":
        result = reply_sales_trend_by_year()
        update_session_memory(
            session_id,
            intent="sales_by_year",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "sales_for_year":
        result = reply_sales_for_year(year)
        update_session_memory(
            session_id,
            intent="sales_for_year",
            entities={"year": year},
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "customer_growth":
        result = reply_customer_growth()
        update_session_memory(
            session_id,
            intent="customer_growth",
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "overview":
        result = reply_analytics_overview()
        update_session_memory(
            session_id,
            intent="overview",
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "forecast":
        result = reply_forecast(message)
        update_session_memory(
            session_id,
            intent="forecast",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "churn":
        result = reply_churn()
        update_session_memory(
            session_id,
            intent="churn",
            chart=result.get("chart"),
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "price":
        result = reply_price(message)
        update_session_memory(
            session_id,
            intent="price",
            entities={"product_id": extract_product_id(message)},
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    if intent == "inventory":
        result = reply_inventory(message)
        update_session_memory(
            session_id,
            intent="inventory",
            entities={"product_id": extract_product_id(message)},
            result_meta=result.get("result_meta"),
            reply=result.get("reply"),
        )
        return result

    context = build_business_context()
    result = text_result(ask_llm(message, context))
    update_session_memory(session_id, reply=result.get("reply"))
    return result


def handle_chatbot_query(message: str, session_id: str = "default", last_chart: dict | None = None):
    memory = get_session_memory(session_id)
    update_session_memory(session_id, user_message=message)

    if last_chart:
        memory["last_chart"] = last_chart

    msg = message.lower().strip()
    if msg in ["yes", "ok", "sure", "go ahead"]:
        return text_result(
            "Please specify the chart or analysis you want, for example: 'sales by year chart', 'forecast chart', 'top products chart', 'profit chart', 'category chart', 'product drilldown', 'product priority', 'strategic analysis', or 'business summary'."
        )

    intent = infer_intent(message, memory)
    return handle_intent(intent, message, session_id, memory)