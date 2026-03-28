from fastapi import APIRouter, Header
from ..services.inventory_service import recommend_inventory
from ..services.user_data_service import resolve_csv_path_from_token

router = APIRouter(prefix="/inventory", tags=["Inventory"])


@router.get("/recommend/{product_id}")
def inventory_recommend(product_id: str, x_auth_token: str | None = Header(default=None)):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return {
            "message": "Inventory recommendation failed.",
            "result": {
                "status": "error",
                "message": auth_error["message"],
            },
        }

    result = recommend_inventory(product_id, csv_path=csv_path)
    return {
        "message": "Inventory recommendation generated.",
        "result": result
    }