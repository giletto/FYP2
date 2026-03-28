from fastapi import APIRouter, Header
from pydantic import BaseModel

from ..services.forecast_service import generate_forecast
from ..services.xgb_forecast_service import generate_forecast_xgb
from ..services.user_data_service import resolve_csv_path_from_token

router = APIRouter(prefix="/forecast", tags=["Forecast"])


class ForecastRequest(BaseModel):
    days: int = 7


@router.post("/sales")
def forecast_sales(request: ForecastRequest, x_auth_token: str | None = Header(default=None)):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return {
            "message": "Forecast failed.",
            "forecast": {
                "status": "error",
                "message": auth_error["message"],
            },
        }

    results = generate_forecast(request.days, csv_path=csv_path)
    return {
        "message": "Prophet forecast generated successfully.",
        "forecast": results
    }


@router.post("/sales_xgb")
def forecast_sales_xgb(request: ForecastRequest, x_auth_token: str | None = Header(default=None)):
    csv_path, auth_error = resolve_csv_path_from_token(x_auth_token)
    if auth_error:
        return {
            "message": "XGBoost forecast failed.",
            "forecast": {
                "status": "error",
                "message": auth_error["message"],
            },
        }

    results = generate_forecast_xgb(request.days, csv_path=csv_path)
    return {
        "message": "XGBoost forecast generated successfully.",
        "forecast": results
    }