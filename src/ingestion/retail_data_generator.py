
"""
Retail Data Generator
---------------------
Generates realistic, interconnected retail datasets.

Datasets:
1. Customers
2. Products
3. Orders
4. Order Items
5. Payments

Output: data/raw/
"""

import json
import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

CUSTOMER_COUNT = 1000
PRODUCT_COUNT = 200
ORDER_COUNT = 10000
ITEMS_PER_ORDER = 2

SEED = 42

random.seed(SEED)
np.random.seed(SEED)

fake = Faker("en_IN")
Faker.seed(SEED)

RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 1. CUSTOMER DATA
# --------------------------------------------------

def generate_customers():

    print("Generating customers...")

    customers = []

    cities = [
        "Hyderabad",
        "Bangalore",
        "Chennai",
        "Mumbai",
        "Delhi",
        "Pune",
        "Kolkata",
        "Ahmedabad",
        "Jaipur",
        "Kochi"
    ]

    for i in range(1, CUSTOMER_COUNT + 1):

        customer = {
            "customer_id": f"CUST{i:05d}",
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": f"customer{i:05d}@example.com",
            "phone": fake.msisdn()[:10],
            "city": random.choice(cities),
            "state": fake.state(),
            "country": "India",
            "postal_code": fake.postcode(),
            "customer_segment": random.choice(
                ["Regular", "Premium", "VIP"]
            ),
            "registration_date": fake.date_between(
                start_date="-3y",
                end_date="-30d"
            ).isoformat(),
            "created_at": datetime.now().isoformat()
        }

        customers.append(customer)

    df = pd.DataFrame(customers)

    return df


# --------------------------------------------------
# 2. PRODUCT DATA
# --------------------------------------------------

def generate_products():

    print("Generating products...")

    categories = {
        "Electronics": ["Laptop", "Smartphone", "Headphones", "Tablet"],
        "Fashion": ["Shirt", "Jeans", "Shoes", "Jacket"],
        "Home": ["Furniture", "Lamp", "Cookware", "Bedding"],
        "Beauty": ["Skincare", "Perfume", "Makeup", "Haircare"],
        "Sports": ["Fitness Equipment", "Sportswear", "Accessories"],
        "Books": ["Fiction", "Education", "Business", "Technology"]
    }

    products = []

    for i in range(1, PRODUCT_COUNT + 1):

        category = random.choice(list(categories.keys()))
        product_type = random.choice(categories[category])

        price = round(random.uniform(199, 75000), 2)

        product = {
            "product_id": f"PROD{i:04d}",
            "product_name": f"{product_type} Model {i}",
            "category": category,
            "product_type": product_type,
            "brand": random.choice(
                ["Nova", "TechPro", "UrbanStyle", "HomePlus", "Prime"]
            ),
            "unit_price": price,
            "cost_price": round(price * random.uniform(0.50, 0.85), 2),
            "stock_quantity": random.randint(0, 500),
            "is_active": random.choice([True, True, True, False]),
            "created_at": datetime.now().isoformat()
        }

        products.append(product)

    return pd.DataFrame(products)


# --------------------------------------------------
# 3. ORDER AND ORDER ITEM DATA
# --------------------------------------------------

def generate_orders(customers, products):

    print("Generating orders and order items...")

    orders = []
    order_items = []

    customer_ids = customers["customer_id"].tolist()

    product_records = products.to_dict("records")

    order_statuses = [
        "PENDING",
        "PROCESSING",
        "SHIPPED",
        "DELIVERED",
        "CANCELLED",
        "RETURNED"
    ]

    status_weights = [10, 12, 15, 48, 10, 5]

    start_date = datetime(2025, 1, 1)
    end_date = datetime(2026, 12, 18)

    total_days = (end_date - start_date).days

    for i in range(1, ORDER_COUNT + 1):

        order_id = f"ORD{i:06d}"

        customer_id = random.choice(customer_ids)

        order_date = start_date + timedelta(
            days=random.randint(0, total_days),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )

        status = random.choices(
            order_statuses,
            weights=status_weights,
            k=1
        )[0]

        selected_products = random.sample(
            product_records,
            ITEMS_PER_ORDER
        )

        order_total = 0

        for item_number, product in enumerate(selected_products, 1):

            quantity = random.randint(1, 4)

            unit_price = product["unit_price"]

            discount_percent = random.choice(
                [0, 0, 5, 10, 15, 20]
            )

            gross_amount = quantity * unit_price

            discount_amount = round(
                gross_amount * discount_percent / 100,
                2
            )

            line_total = round(
                gross_amount - discount_amount,
                2
            )

            order_total += line_total

            order_items.append({
                "order_item_id": f"{order_id}-ITEM{item_number}",
                "order_id": order_id,
                "product_id": product["product_id"],
                "quantity": quantity,
                "unit_price": unit_price,
                "discount_percent": discount_percent,
                "discount_amount": discount_amount,
                "line_total": line_total
            })

        shipping_fee = 0 if order_total >= 5000 else 99

        tax_amount = round(order_total * 0.05, 2)

        final_total = round(
            order_total + shipping_fee + tax_amount,
            2
        )

        orders.append({
            "order_id": order_id,
            "customer_id": customer_id,
            "order_date": order_date.isoformat(),
            "order_status": status,
            "subtotal": round(order_total, 2),
            "shipping_fee": shipping_fee,
            "tax_amount": tax_amount,
            "total_amount": final_total,
            "currency": "INR",
            "updated_at": order_date.isoformat()
        })

    return pd.DataFrame(orders), pd.DataFrame(order_items)


# --------------------------------------------------
# 4. PAYMENT DATA
# --------------------------------------------------

def generate_payments(orders):

    print("Generating payments...")

    payments = []

    payment_methods = [
        "UPI",
        "CREDIT_CARD",
        "DEBIT_CARD",
        "NET_BANKING",
        "CASH_ON_DELIVERY"
    ]

    payment_status_mapping = {
        "PENDING": ["PENDING", "FAILED"],
        "PROCESSING": ["PAID", "PENDING"],
        "SHIPPED": ["PAID"],
        "DELIVERED": ["PAID"],
        "CANCELLED": ["REFUNDED", "FAILED"],
        "RETURNED": ["REFUNDED"]
    }

    for order in orders.to_dict("records"):

        payment_status = random.choice(
            payment_status_mapping[order["order_status"]]
        )

        payment = {
            "payment_id": f"PAY-{order['order_id']}",
            "order_id": order["order_id"],
            "payment_method": random.choice(payment_methods),
            "payment_status": payment_status,
            "payment_amount": order["total_amount"],
            "currency": "INR",
            "transaction_reference": (
                f"TXN{random.randint(10000000, 99999999)}"
            ),
            "payment_date": order["order_date"],
            "created_at": datetime.now().isoformat()
        }

        payments.append(payment)

    return pd.DataFrame(payments)


# --------------------------------------------------
# 5. SAVE DATASETS
# --------------------------------------------------

def save_dataset(df, filename):

    csv_path = RAW_DATA_DIR / f"{filename}.csv"
    json_path = RAW_DATA_DIR / f"{filename}.json"

    df.to_csv(csv_path, index=False)

    df.to_json(
        json_path,
        orient="records",
        lines=True,
        date_format="iso"
    )

    print(f"Saved: {csv_path}")
    print(f"Saved: {json_path}")


# --------------------------------------------------
# 6. DATA QUALITY VALIDATION
# --------------------------------------------------

def validate_datasets(
    customers,
    products,
    orders,
    order_items,
    payments
):

    print("\n" + "=" * 55)
    print("RETAIL DATA QUALITY VALIDATION")
    print("=" * 55)

    datasets = {
        "customers": customers,
        "products": products,
        "orders": orders,
        "order_items": order_items,
        "payments": payments
    }

    for name, df in datasets.items():

        print(f"\n{name.upper()}")

        print(f"Records: {len(df):,}")

        print(f"Columns: {len(df.columns)}")

        print(f"Duplicate rows: {df.duplicated().sum()}")

        print(f"Missing values: {df.isnull().sum().sum()}")

    assert customers["customer_id"].is_unique
    assert products["product_id"].is_unique
    assert orders["order_id"].is_unique
    assert order_items["order_item_id"].is_unique
    assert payments["payment_id"].is_unique

    assert set(orders["customer_id"]).issubset(
        set(customers["customer_id"])
    )

    assert set(order_items["order_id"]).issubset(
        set(orders["order_id"])
    )

    assert set(order_items["product_id"]).issubset(
        set(products["product_id"])
    )

    assert set(payments["order_id"]) == set(orders["order_id"])

    assert len(order_items) == ORDER_COUNT * ITEMS_PER_ORDER

    assert np.allclose(
        orders["total_amount"].to_numpy(),
        (
            orders["subtotal"]
            + orders["shipping_fee"]
            + orders["tax_amount"]
        ).to_numpy()
    )

    print("\nAll primary key and relationship checks passed!")


# --------------------------------------------------
# 7. GENERATION SUMMARY
# --------------------------------------------------

def save_summary(datasets):

    summary = {
        "project": "Retail Data Conversational Analytics",
        "generated_at": datetime.now().isoformat(),
        "random_seed": SEED,
        "datasets": {
            name: {
                "record_count": len(df),
                "column_count": len(df.columns)
            }
            for name, df in datasets.items()
        }
    }

    summary_path = RAW_DATA_DIR / "generation_summary.json"

    with open(summary_path, "w", encoding="utf-8") as file:

        json.dump(summary, file, indent=4)

    print(f"\nGeneration summary saved: {summary_path}")


# --------------------------------------------------
# MAIN EXECUTION
# --------------------------------------------------

def main():

    print("\nRETAIL DATA GENERATION STARTED")
    print("=" * 55)

    customers = generate_customers()

    products = generate_products()

    orders, order_items = generate_orders(
        customers,
        products
    )

    payments = generate_payments(orders)

    datasets = {
        "customers": customers,
        "products": products,
        "orders": orders,
        "order_items": order_items,
        "payments": payments
    }

    for name, df in datasets.items():

        save_dataset(df, name)

    validate_datasets(
        customers,
        products,
        orders,
        order_items,
        payments
    )

    save_summary(datasets)

    print("\n" + "=" * 55)
    print("RETAIL DATA GENERATION COMPLETED SUCCESSFULLY")
    print("=" * 55)

    print(f"Total records generated: {sum(len(df) for df in datasets.values()):,}")


if __name__ == "__main__":
    main()
