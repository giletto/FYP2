import pandas as pd
from pathlib import Path
import numpy as np

DATA_PATH = Path("ml/data/transactions.csv")
OUTPUT_PATH = Path("ml/models/inventory_recommendations.csv")

print("Starting inventory optimization training...")

if not DATA_PATH.exists():
    raise FileNotFoundError(f"Dataset not found at {DATA_PATH}")

print("Reading dataset...")
df = pd.read_csv(DATA_PATH)

required_cols = {"product_id", "date", "quantity"}
missing = required_cols - set(df.columns)

if missing:
    raise ValueError(f"Dataset missing columns: {missing}")

print("Cleaning dataset...")

df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")

df = df.dropna(subset=["product_id", "date", "quantity"])

print("Aggregating daily demand...")

daily = (
    df.groupby(["product_id", "date"])["quantity"]
    .sum()
    .reset_index()
)

print("Calculating demand statistics...")

stats = daily.groupby("product_id").agg(
    avg_daily_demand=("quantity", "mean"),
    std_daily_demand=("quantity", "std")
).reset_index()

stats["std_daily_demand"] = stats["std_daily_demand"].fillna(0)

print("Calculating EOQ and safety stock...")

lead_time = 7
service_level_z = 1.65
ordering_cost = 50
holding_cost = 2

annual_demand = stats["avg_daily_demand"] * 365

stats["EOQ"] = np.sqrt((2 * annual_demand * ordering_cost) / holding_cost)

stats["safety_stock"] = (
    service_level_z
    * stats["std_daily_demand"]
    * np.sqrt(lead_time)
)

stats["reorder_point"] = (
    stats["avg_daily_demand"] * lead_time
) + stats["safety_stock"]

print("Saving inventory recommendations...")

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
stats.to_csv(OUTPUT_PATH, index=False)

print("Inventory optimization file saved to:")
print(OUTPUT_PATH)

print("Training completed successfully.")