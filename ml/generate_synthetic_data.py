import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os

# Config
N_TRANSACTIONS = 8000           # between 5k–10k like your scope
N_PRODUCTS = 80                 # 50–100 products
N_CUSTOMERS = 300               # 200–500 customers
START_DATE = datetime(2024, 12, 1)
END_DATE = datetime(2025, 12, 31)

np.random.seed(42)
random.seed(42)

# Generate product catalog
product_ids = [f"P{i:03d}" for i in range(1, N_PRODUCTS + 1)]
categories = ["Beverages", "Snacks", "Fresh", "Household", "Personal Care"]
product_categories = np.random.choice(categories, size=N_PRODUCTS)

base_prices = np.random.uniform(5, 100, size=N_PRODUCTS).round(2)
product_df = pd.DataFrame({
    "product_id": product_ids,
    "category": product_categories,
    "base_price": base_prices
})

# Generate customers
customer_ids = [f"C{i:03d}" for i in range(1, N_CUSTOMERS + 1)]
customer_segments = ["Regular", "Occasional", "VIP"]
customer_segment_choice = np.random.choice(customer_segments, size=N_CUSTOMERS, p=[0.6, 0.3, 0.1])

customer_df = pd.DataFrame({
    "customer_id": customer_ids,
    "segment": customer_segment_choice
})

# Helper: random date between START_DATE and END_DATE
def random_date(start, end):
    delta = end - start
    random_days = random.randrange(delta.days + 1)
    return start + timedelta(days=random_days)

# Generate transactions
transaction_rows = []

for i in range(1, N_TRANSACTIONS + 1):
    t_id = f"T{i:05d}"
    t_date = random_date(START_DATE, END_DATE)
    
    cust = random.choice(customer_ids)
    prod = random.choice(product_ids)
    
    # Look up product base price and category
    prod_info = product_df[product_df["product_id"] == prod].iloc[0]
    base_price = prod_info["base_price"]
    category = prod_info["category"]
    
    # Quantity: small for expensive items, larger for cheap items
    if base_price > 70:
        qty = np.random.randint(1, 3)
    elif base_price > 30:
        qty = np.random.randint(1, 5)
    else:
        qty = np.random.randint(1, 10)
    
    # Simple promo flag (e.g. more promos in Nov/Dec)
    promo = 1 if (t_date.month in [11, 12] and random.random() < 0.4) else 0
    
    # Final price with small noise
    price = float(base_price * np.random.uniform(0.9, 1.1))
    price = round(price, 2)
    
    revenue = round(price * qty, 2)
    
    transaction_rows.append({
        "transaction_id": t_id,
        "date": t_date.strftime("%Y-%m-%d"),
        "customer_id": cust,
        "product_id": prod,
        "category": category,
        "quantity": qty,
        "unit_price": price,
        "promo_flag": promo,
        "revenue": revenue
    })

transactions_df = pd.DataFrame(transaction_rows)

# Sort by date
transactions_df = transactions_df.sort_values("date").reset_index(drop=True)

# Ensure output folder exists
output_dir = "ml/data"
os.makedirs(output_dir, exist_ok=True)

# Save CSV
output_path = os.path.join(output_dir, "transactions.csv")
transactions_df.to_csv(output_path, index=False)

print(f"Synthetic transactions data saved to: {output_path}")
print(transactions_df.head())
print(f"\nTotal rows: {len(transactions_df)}")
