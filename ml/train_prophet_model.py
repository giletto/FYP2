from pathlib import Path
import pandas as pd
import joblib
from prophet import Prophet

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "transactions.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "sales_forecast_prophet.pkl"

print("Starting Prophet training...")

if not DATA_PATH.exists():
    raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

print("Reading dataset...")
df = pd.read_csv(DATA_PATH)

print("Cleaning data...")
df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["revenue"] = pd.to_numeric(df["revenue"], errors="coerce")

df = df.dropna(subset=["date", "revenue"])

print("Aggregating daily revenue...")
daily = (
    df.groupby("date", as_index=False)["revenue"]
    .sum()
    .rename(columns={"date": "ds", "revenue": "y"})
    .sort_values("ds")
)

print("Rows used for training:", len(daily))

print("Training Prophet model...")
model = Prophet(
    daily_seasonality=True,
    weekly_seasonality=True,
    yearly_seasonality=True
)

model.fit(daily)

print("Saving model...")

MODEL_DIR.mkdir(parents=True, exist_ok=True)
joblib.dump(model, MODEL_PATH)

print("Model saved to:", MODEL_PATH)
print("Training completed successfully.")