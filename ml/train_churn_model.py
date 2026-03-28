import pandas as pd
from pathlib import Path
from datetime import timedelta
import joblib

from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from xgboost import XGBClassifier


DATA_PATH = Path("ml/data/transactions.csv")
MODEL_PATH = Path("ml/models/customer_churn_xgb.pkl")


print("Starting churn model training...")

if not DATA_PATH.exists():
    raise FileNotFoundError(f"Dataset not found at {DATA_PATH}")

print("Reading dataset...")
df = pd.read_csv(DATA_PATH)

print("Cleaning dataset...")
df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["revenue"] = pd.to_numeric(df["revenue"], errors="coerce")

df = df.dropna(subset=["date", "customer_id", "revenue"])

if df.empty:
    raise ValueError("Dataset has no valid rows after cleaning.")

print("Building RFM features...")

snapshot_date = df["date"].max() + timedelta(days=1)

rfm = df.groupby("customer_id").agg(
    recency=("date", lambda x: (snapshot_date - x.max()).days),
    frequency=("transaction_id", "nunique") if "transaction_id" in df.columns else ("date", "count"),
    monetary=("revenue", "sum"),
).reset_index()

print("Creating churn labels...")

# simple churn rule:
# customer considered churned if no purchase in last 90 days

rfm["churn"] = (rfm["recency"] > 90).astype(int)

print("Feature matrix created.")

X = rfm[["recency", "frequency", "monetary"]]
y = rfm["churn"]

print("Splitting dataset...")

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

print("Training XGBoost model...")

model = XGBClassifier(
    n_estimators=200,
    max_depth=5,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    eval_metric="logloss",
)

model.fit(X_train, y_train)

print("Evaluating model...")

preds = model.predict(X_test)

print(classification_report(y_test, preds))

print("Saving model...")

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

joblib.dump(model, MODEL_PATH)

print(f"Model saved to: {MODEL_PATH}")

print("Churn training completed successfully.")