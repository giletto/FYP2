import requests

OLLAMA_URL = "http://localhost:11434/api/generate"


def ask_llm(prompt: str, context: str = ""):
    full_prompt = f"""
You are an AI Business Assistant for an SME analytics dashboard.

Rules:
- Answer like a helpful business analyst.
- Use only the provided business context.
- Do not invent facts, trends, or numbers.
- If something is not explicitly supported by the context, say that clearly.
- Keep the answer practical, concise, and conversational.
- Prefer recommendations that directly follow from the available analytics, forecast, churn, price, or inventory information.

Business context:
{context if context else "No structured business context provided."}

User question:
{prompt}

Answer:
"""

    payload = {
        "model": "llama3",
        "prompt": full_prompt,
        "stream": False,
    }

    response = requests.post(OLLAMA_URL, json=payload)

    if response.status_code != 200:
        return "LLM request failed."

    data = response.json()
    return data.get("response", "").strip()