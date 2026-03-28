from typing import Any, Dict, Optional

from fastapi import APIRouter
from pydantic import BaseModel

from ..services.chatbot_service import handle_chatbot_query

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"
    last_chart: Optional[Dict[str, Any]] = None


@router.post("/query")
def chatbot_query(request: ChatRequest):
    result = handle_chatbot_query(
        message=request.message,
        session_id=request.session_id or "default",
        last_chart=request.last_chart,
    )

    return {
        "status": "ok",
        "reply": result.get("reply", ""),
        "chart": result.get("chart"),
        "charts": result.get("charts", []),
    }