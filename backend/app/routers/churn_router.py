from fastapi import APIRouter, Header
from ..services.churn_service import predict_churn_for_all
from ..services.user_data_service import resolve_csv_path_from_token

router = APIRouter(prefix="/churn", tags=["Churn"])


@router.get("/predict")
def churn_predict_all(x_auth_token: str | None = Header(default=None)):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return {
            "message": "Churn prediction failed.",
            "customers": {
                "status": "error",
                "message": auth_error["message"],
            },
        }

    results = predict_churn_for_all(csv_path=csv_path)
    return {
        "message": "Churn prediction generated successfully.",
        "customers": results
    }