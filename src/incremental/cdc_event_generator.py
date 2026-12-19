
import json
import random
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
CDC_DIR = ROOT / "data" / "cdc"

CDC_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)

BATCH_ID = f"CDC_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}"
EVENTS = []


def add_event(dataset, operation, record_id, before, after):
    EVENTS.append({
        "event_id": str(uuid.uuid4()),
        "batch_id": BATCH_ID,
        "dataset": dataset,
        "operation": operation,
        "record_id": str(record_id),
        "before": before,
        "after": after,
        "event_timestamp": datetime.now(UTC).isoformat()
    })


def generate_customer_events():
    df = pd.read_csv(RAW / "customers.csv", dtype=str)

    # INSERT: new customer
    new_customer = df.iloc[0].to_dict()
    new_customer.update({
        "customer_id": "CUST_CDC_001",
        "first_name": "CDC",
        "last_name": "NewCustomer",
        "email": "cdc.newcustomer@example.com",
        "phone": "9000000001",
        "city": "Hyderabad",
        "state": "Telangana",
        "country": "INDIA",
        "postal_code": "500001",
        "customer_segment": "PREMIUM",
        "registration_date": datetime.now().date().isoformat(),
        "created_at": datetime.now(UTC).isoformat()
    })

    add_event(
        "customers", "INSERT",
        new_customer["customer_id"], None, new_customer
    )

    # UPDATE: existing customer
    existing = df.iloc[0].to_dict()
    updated = existing.copy()
    updated["city"] = "Hyderabad"
    updated["customer_segment"] = "PREMIUM"

    add_event(
        "customers", "UPDATE",
        existing["customer_id"], existing, updated
    )

    # DELETE: existing customer (soft-delete event)
    delete_record = df.iloc[1].to_dict()

    add_event(
        "customers", "DELETE",
        delete_record["customer_id"], delete_record, None
    )


def generate_order_events():
    df = pd.read_csv(RAW / "orders.csv", dtype=str)
    customers = pd.read_csv(RAW / "customers.csv", dtype=str)

    # INSERT: new order
    new_order = df.iloc[0].to_dict()
    new_order.update({
        "order_id": "ORD_CDC_001",
        "customer_id": customers.iloc[0]["customer_id"],
        "order_date": datetime.now().date().isoformat(),
        "order_status": "PENDING",
        "subtotal": "2500.00",
        "shipping_fee": "100",
        "tax_amount": "468.00",
        "total_amount": "3068.00",
        "currency": "INR",
        "updated_at": datetime.now(UTC).isoformat()
    })

    add_event(
        "orders", "INSERT",
        new_order["order_id"], None, new_order
    )

    # UPDATE: existing order
    existing = df.iloc[0].to_dict()
    updated = existing.copy()
    updated["order_status"] = "SHIPPED"
    updated["updated_at"] = datetime.now(UTC).isoformat()

    add_event(
        "orders", "UPDATE",
        existing["order_id"], existing, updated
    )

    # DELETE: existing order (soft-delete event)
    delete_record = df.iloc[1].to_dict()

    add_event(
        "orders", "DELETE",
        delete_record["order_id"], delete_record, None
    )


def generate_product_events():
    df = pd.read_csv(RAW / "products.csv", dtype=str)

    # INSERT: new product
    new_product = df.iloc[0].to_dict()
    new_product.update({
        "product_id": "PROD_CDC_001",
        "product_name": "CDC Demo Product",
        "category": "ELECTRONICS",
        "product_type": "ACCESSORY",
        "brand": "CDC BRAND",
        "unit_price": "1999.00",
        "cost_price": "1200.00",
        "stock_quantity": "100",
        "is_active": "True",
        "created_at": datetime.now(UTC).isoformat()
    })

    add_event(
        "products", "INSERT",
        new_product["product_id"], None, new_product
    )

    # UPDATE: existing product
    existing = df.iloc[0].to_dict()
    updated = existing.copy()
    updated["unit_price"] = "2499.00"
    updated["stock_quantity"] = "75"

    add_event(
        "products", "UPDATE",
        existing["product_id"], existing, updated
    )

    # DELETE: existing product (soft-delete event)
    delete_record = df.iloc[1].to_dict()

    add_event(
        "products", "DELETE",
        delete_record["product_id"], delete_record, None
    )


def main():
    print("=" * 55)
    print("RETAIL CDC EVENT GENERATOR")
    print("=" * 55)

    generate_customer_events()
    generate_order_events()
    generate_product_events()

    output = CDC_DIR / f"{BATCH_ID}.json"

    with open(output, "w", encoding="utf-8") as file:
        json.dump(EVENTS, file, indent=4, default=str)

    events_df = pd.DataFrame(EVENTS)

    summary = (
        events_df
        .groupby(["dataset", "operation"])
        .size()
        .reset_index(name="event_count")
    )

    print("\nCDC EVENT SUMMARY")
    print(summary.to_string(index=False))

    print(f"\nTotal events: {len(EVENTS)}")
    print(f"Batch ID: {BATCH_ID}")
    print(f"Output file: {output}")


if __name__ == "__main__":
    main()
