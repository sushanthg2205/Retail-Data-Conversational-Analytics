
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

# --------------------------------------------------
# PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "data" / "cdc" / "state"
SILVER = ROOT / "data" / "silver"
GOLD = ROOT / "data" / "gold"

GOLD.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def read_parquet(path):
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    return pd.read_parquet(path)


def save_gold(df, filename):
    output_path = GOLD / filename

    df.to_parquet(
        output_path,
        engine="pyarrow",
        compression="snappy",
        index=False
    )

    print(f"{filename}: {len(df)} records saved")


def validate_gold():
    files = [
        "gold_sales_summary.parquet",
        "gold_product_performance.parquet",
        "gold_customer_analytics.parquet",
        "gold_daily_sales.parquet",
        "gold_payment_analytics.parquet"
    ]

    report = {
        "pipeline": "Retail Incremental Gold Transformation",
        "processed_at": datetime.now(UTC).isoformat(),
        "source": "CDC State and Silver",
        "tables": []
    }

    for filename in files:
        path = GOLD / filename
        df = read_parquet(path)

        report["tables"].append({
            "table": filename.replace(".parquet", ""),
            "records": len(df),
            "file_size_bytes": path.stat().st_size,
            "status": "SUCCESS" if len(df) > 0 else "FAILED"
        })

    report["total_tables"] = len(report["tables"])
    report["successful_tables"] = sum(
        1 for table in report["tables"]
        if table["status"] == "SUCCESS"
    )

    report_path = GOLD / "incremental_gold_quality_report.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nGOLD VALIDATION")
    print("-" * 60)

    for table in report["tables"]:
        print(f"{table['table']}: {table['records']} records - {table['status']}")

    print(f"\nSuccessful tables: {report['successful_tables']}/{report['total_tables']}")


# --------------------------------------------------
# MAIN PIPELINE
# --------------------------------------------------

def main():

    print("=" * 60)
    print("RETAIL INCREMENTAL GOLD TRANSFORMATION")
    print("=" * 60)

    # Load current CDC state.
    customers = read_parquet(STATE / "customers.parquet")
    orders = read_parquet(STATE / "orders.parquet")
    products = read_parquet(STATE / "products.parquet")

    # Load supporting Silver datasets.
    order_items = read_parquet(SILVER / "order_items.parquet")
    payments = read_parquet(SILVER / "payments.parquet")

    print("\nSOURCE RECORD COUNTS")
    print("-" * 60)
    print(f"Customers: {len(customers)}")
    print(f"Orders: {len(orders)}")
    print(f"Products: {len(products)}")
    print(f"Order items: {len(order_items)}")
    print(f"Payments: {len(payments)}")

    # Keep supporting records only for orders that still exist.
    active_order_ids = set(orders["order_id"])

    current_order_items = order_items[
        order_items["order_id"].isin(active_order_ids)
    ].copy()

    current_payments = payments[
        payments["order_id"].isin(active_order_ids)
    ].copy()

    # --------------------------------------------------
    # 1. SALES SUMMARY
    # --------------------------------------------------

    print("\n1. Updating sales summary...")

    sales_summary = pd.DataFrame([{
        "total_orders": orders["order_id"].nunique(),
        "unique_customers": orders["customer_id"].nunique(),
        "total_revenue": round(orders["total_amount"].sum(), 2),
        "average_order_value": round(orders["total_amount"].mean(), 2),
        "minimum_order_value": round(orders["total_amount"].min(), 2),
        "maximum_order_value": round(orders["total_amount"].max(), 2),
        "generated_at": datetime.now(UTC)
    }])

    save_gold(sales_summary, "gold_sales_summary.parquet")

    # --------------------------------------------------
    # 2. PRODUCT PERFORMANCE
    # --------------------------------------------------

    print("\n2. Updating product performance...")

    product_sales = (
        current_order_items
        .groupby("product_id")
        .agg(
            units_sold=("quantity", "sum"),
            total_orders=("order_id", "nunique"),
            total_revenue=("line_total", "sum"),
            average_selling_price=("unit_price", "mean")
        )
        .reset_index()
    )

    product_performance = products.merge(
        product_sales,
        on="product_id",
        how="left"
    )

    for column in ["units_sold", "total_orders", "total_revenue"]:
        product_performance[column] = (
            product_performance[column].fillna(0)
        )

    product_performance["average_selling_price"] = (
        product_performance["average_selling_price"].fillna(0)
    )

    product_performance["profit_estimate"] = (
        product_performance["total_revenue"]
        - product_performance["units_sold"]
        * product_performance["cost_price"]
    ).round(2)

    product_performance["total_revenue"] = (
        product_performance["total_revenue"].round(2)
    )

    product_performance["average_selling_price"] = (
        product_performance["average_selling_price"].round(2)
    )

    product_performance = product_performance.sort_values(
        "total_revenue",
        ascending=False
    )

    save_gold(
        product_performance,
        "gold_product_performance.parquet"
    )

    # --------------------------------------------------
    # 3. CUSTOMER ANALYTICS
    # --------------------------------------------------

    print("\n3. Updating customer analytics...")

    customer_orders = (
        orders
        .groupby("customer_id")
        .agg(
            total_orders=("order_id", "nunique"),
            total_spent=("total_amount", "sum"),
            average_order_value=("total_amount", "mean"),
            last_order_date=("order_date", "max")
        )
        .reset_index()
    )

    customer_analytics = customers.merge(
        customer_orders,
        on="customer_id",
        how="left"
    )

    # Standardize customer segment values.
    customer_analytics["customer_segment"] = (
        customer_analytics["customer_segment"]
        .astype("string")
        .str.strip()
        .str.title()
    )
    customer_analytics["total_orders"] = (
        customer_analytics["total_orders"].fillna(0)
    )

    customer_analytics["total_spent"] = (
        customer_analytics["total_spent"].fillna(0).round(2)
    )

    customer_analytics["average_order_value"] = (
        customer_analytics["average_order_value"].fillna(0).round(2)
    )

    customer_analytics["customer_value_segment"] = "NO PURCHASE"

    customer_analytics.loc[
        customer_analytics["total_spent"] > 0,
        "customer_value_segment"
    ] = "LOW VALUE"

    customer_analytics.loc[
        customer_analytics["total_spent"] >= 25000,
        "customer_value_segment"
    ] = "MEDIUM VALUE"

    customer_analytics.loc[
        customer_analytics["total_spent"] >= 100000,
        "customer_value_segment"
    ] = "HIGH VALUE"

    customer_analytics = customer_analytics.sort_values(
        "total_spent",
        ascending=False
    )

    save_gold(
        customer_analytics,
        "gold_customer_analytics.parquet"
    )

    # --------------------------------------------------
    # 4. DAILY SALES
    # --------------------------------------------------

    print("\n4. Updating daily sales...")

    orders_for_daily = orders.copy()
    orders_for_daily["sales_date"] = pd.to_datetime(
        orders_for_daily["order_date"]
    ).dt.date

    daily_sales = (
        orders_for_daily
        .groupby("sales_date")
        .agg(
            total_orders=("order_id", "nunique"),
            unique_customers=("customer_id", "nunique"),
            total_revenue=("total_amount", "sum"),
            average_order_value=("total_amount", "mean")
        )
        .reset_index()
    )

    daily_sales["total_revenue"] = (
        daily_sales["total_revenue"].round(2)
    )

    daily_sales["average_order_value"] = (
        daily_sales["average_order_value"].round(2)
    )

    daily_sales = daily_sales.sort_values("sales_date")

    save_gold(daily_sales, "gold_daily_sales.parquet")

    # --------------------------------------------------
    # 5. PAYMENT ANALYTICS
    # --------------------------------------------------

    print("\n5. Updating payment analytics...")

    payment_analytics = (
        current_payments
        .groupby(["payment_method", "payment_status"])
        .agg(
            total_payments=("payment_id", "nunique"),
            total_payment_amount=("payment_amount", "sum"),
            average_payment_amount=("payment_amount", "mean")
        )
        .reset_index()
    )

    payment_analytics["total_payment_amount"] = (
        payment_analytics["total_payment_amount"].round(2)
    )

    payment_analytics["average_payment_amount"] = (
        payment_analytics["average_payment_amount"].round(2)
    )

    payment_analytics = payment_analytics.sort_values(
        ["payment_method", "payment_status"]
    )

    save_gold(
        payment_analytics,
        "gold_payment_analytics.parquet"
    )

    # --------------------------------------------------
    # VALIDATION
    # --------------------------------------------------

    validate_gold()

    print("\n" + "=" * 60)
    print("INCREMENTAL GOLD TRANSFORMATION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()
