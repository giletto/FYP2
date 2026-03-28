import json
from .llm_service import ask_llm
from .chatbot_service import (
    reply_analytics_overview,
    reply_forecast,
    reply_churn,
    reply_price,
    reply_inventory,
    reply_top_products,
    reply_sales_trend_by_year,
)

AVAILABLE_TOOLS = {
    "analytics_overview": {
        "description": "Business overview with revenue, orders, customers, and date range.",
        "fn": lambda args: reply_analytics_overview(),
    },
    "forecast_sales": {
        "description": "Revenue forecast for a future duration. Use when user asks about future sales, next week, next 2 weeks, or prediction.",
        "fn": lambda args: reply_forecast(args.get("message", "forecast for next 7 days")),
    },
    "churn_predict": {
        "description": "Customer churn risk analysis and top risky customers.",
        "fn": lambda args: reply_churn(),
    },
    "price_optimize": {
        "description": "Price recommendation for a specific product_id.",
        "fn": lambda args: reply_price(args.get("message", "")),
    },
    "inventory_recommend": {
        "description": "Inventory recommendation for a specific product_id.",
        "fn": lambda args: reply_inventory(args.get("message", "")),
    },
    "top_products": {
        "description": "Top-performing products by revenue.",
        "fn": lambda args: reply_top_products(),
    },
    "sales_by_year": {
        "description": "Yearly sales, orders, and active customer trend.",
        "fn": lambda args: reply_sales_trend_by_year(),
    },
}


def choose_tools_with_llm(user_message: str):
    tool_list = "\n".join(
        [f"- {name}: {meta['description']}" for name, meta in AVAILABLE_TOOLS.items()]
    )

    prompt = f"""
You are a tool-selection planner for a business analytics assistant.

Available tools:
{tool_list}

Return ONLY valid JSON in this format:
{{
  "tools": [
    {{"name": "tool_name", "reason": "short reason"}}
  ]
}}

Rules:
- Choose 1 to 3 tools maximum.
- Only choose tools from the available list.
- If the user asks about future sales, use forecast_sales.
- If the user asks about customer risk/retention, use churn_predict.
- If the user asks about products performing well, use top_products.
- If the user asks about year trends, use sales_by_year.
- If the user asks what to improve first / biggest risks / business health, choose multiple relevant tools.
- If product-specific pricing is asked, use price_optimize.
- If product-specific stock/restock is asked, use inventory_recommend.

User question:
{user_message}

JSON:
"""
    raw = ask_llm(prompt, context="")
    try:
        start = raw.find("{")
        end = raw.rfind("}")
        if start == -1 or end == -1:
            return []
        parsed = json.loads(raw[start:end + 1])
        tools = parsed.get("tools", [])
        filtered = [t for t in tools if t.get("name") in AVAILABLE_TOOLS][:3]
        return filtered
    except Exception:
        return []


def run_selected_tools(user_message: str, selected_tools: list):
    outputs = []
    charts = []

    for tool in selected_tools:
        name = tool["name"]
        fn = AVAILABLE_TOOLS[name]["fn"]
        result = fn({"message": user_message})

        if isinstance(result, dict):
            reply = result.get("reply", "")
            chart = result.get("chart")
        else:
            reply = str(result)
            chart = None

        outputs.append({
            "tool": name,
            "reason": tool.get("reason", ""),
            "reply": reply,
        })

        if chart:
            charts.append(chart)

    return outputs, charts


def build_final_agent_answer(user_message: str, tool_outputs: list):
    context_blocks = []
    for item in tool_outputs:
        context_blocks.append(
            f"Tool: {item['tool']}\nReason: {item['reason']}\nResult: {item['reply']}"
        )

    context = "\n\n".join(context_blocks)

    prompt = f"""
You are an AI Business Assistant for an SME analytics dashboard.

Answer the user's question using ONLY the tool results below.
Do not invent facts.
If there are multiple tool results, combine them into a practical recommendation.
Be concise, natural, and business-focused.

User question:
{user_message}

Tool results:
{context}

Final answer:
"""
    return ask_llm(prompt, context="")

def explain_chart_with_llm(user_message: str, last_chart: dict):
    chart_title = last_chart.get("title", "Chart")
    chart_type = last_chart.get("type", "unknown")
    data = last_chart.get("data", [])

    if not data:
        return {
            "reply": "I don't have enough chart data to explain it clearly.",
            "chart": None,
            "tools_used": [],
        }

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

Answer:
"""
    explanation = ask_llm(prompt, context="")

    return {
        "reply": explanation,
        "chart": None,
        "tools_used": ["chart_explainer"],
    }

def handle_agent_query(user_message: str, last_chart: dict | None = None):
    msg = user_message.lower().strip()

    if any(
        phrase in msg
        for phrase in [
            "explain this chart",
            "explain the chart",
            "what does this chart mean",
            "summarize this chart",
            "what does this mean",
        ]
    ):
        if last_chart:
            return explain_chart_with_llm(user_message, last_chart)
        return {
            "reply": "Please generate a chart first, then I can explain it.",
            "chart": None,
            "tools_used": [],
        }

    selected_tools = choose_tools_with_llm(user_message)

    if not selected_tools:
        return {
            "reply": "I couldn't confidently choose the right tools for that question. Try rephrasing it more clearly.",
            "chart": None,
            "tools_used": [],
        }

    tool_outputs, charts = run_selected_tools(user_message, selected_tools)
    final_reply = build_final_agent_answer(user_message, tool_outputs)

    return {
        "reply": final_reply,
        "chart": charts[0] if charts else None,
        "tools_used": [t["name"] for t in selected_tools],
    }