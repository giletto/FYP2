from pathlib import Path
import joblib

# Absolute path to model (safe no matter where you run uvicorn from)
XGB_MODEL_PATH = Path(__file__).resolve().parents[3] / "ml" / "models" / "sales_forecast_xgb.pkl"

_xgb_model = None


def get_xgb_model():
    global _xgb_model
    if _xgb_model is None:
        if not XGB_MODEL_PATH.exists():
            return None
        _xgb_model = joblib.load(XGB_MODEL_PATH)
    return _xgb_model


def generate_forecast_xgb():
    model = get_xgb_model()

    if model is None:
        return {
            "status": "no_model",
            "message": f"XGB model not found at {XGB_MODEL_PATH}. Train/export model first."
        }

    # Placeholder response (replace later with real predict)
    return {
        "status": "ok",
        "forecast": [110, 125, 140, 160]
    }
