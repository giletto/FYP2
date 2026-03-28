from fastapi import APIRouter, Header
from ..services.price_service import recommend_price
from ..services.user_data_service import resolve_csv_path_from_token

router = APIRouter(prefix="/price", tags=["Price"])


@router.get("/optimize/{product_id}")
def price_optimize(product_id: str, x_auth_token: str | None = Header(default=None)):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return {
            "message": "Price optimization failed.",
            "result": {
                "status": "error",
                "message": auth_error["message"],
            },
        }

    result = recommend_price(product_id, csv_path=csv_path)
    return {
        "message": "Price optimization result.",
        "result": result,
    }