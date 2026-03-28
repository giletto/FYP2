from fastapi import APIRouter, Header
from pydantic import BaseModel, Field
from typing import List, Optional

from ..services.evaluation_service import save_sus_result, evaluate_sus
from ..services.auth_service import get_user_by_token

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


class SUSSubmission(BaseModel):
    name: str = Field(..., min_length=1)
    role: str = Field(..., min_length=1)
    responses: List[int] = Field(..., min_length=10, max_length=10)
    comments: Optional[str] = ""

    class Config:
        json_schema_extra = {
            "example": {
                "name": "John Doe",
                "role": "Business Owner",
                "responses": [4, 2, 4, 2, 5, 1, 4, 2, 4, 2],
                "comments": "The dashboard was straightforward and easy to navigate.",
            }
        }


@router.post("/sus")
def submit_sus(payload: SUSSubmission, x_auth_token: str | None = Header(default=None)):
    if not x_auth_token:
        return {
            "status": "error",
            "message": "Missing auth token.",
        }

    user = get_user_by_token(x_auth_token)
    if not user:
        return {
            "status": "error",
            "message": "Session expired or user not found.",
        }

    for value in payload.responses:
        if value < 1 or value > 5:
            return {
                "status": "error",
                "message": "Each SUS response must be between 1 and 5.",
            }

    saved = save_sus_result(
        user_id=user["id"],
        name=payload.name,
        role=payload.role,
        responses=payload.responses,
        comments=payload.comments or "",
    )

    return {
        "status": "ok",
        "message": "Survey submitted successfully.",
        "result": saved,
    }


@router.get("/sus")
def get_sus_summary(x_auth_token: str | None = Header(default=None)):
    if not x_auth_token:
        return {
            "status": "error",
            "message": "Missing auth token.",
        }

    user = get_user_by_token(x_auth_token)
    if not user:
        return {
            "status": "error",
            "message": "Session expired or user not found.",
        }

    result = evaluate_sus(user_id=user["id"])
    return {
        "status": "ok",
        "sus": result,
    }