
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

# --------------------------------------------------
# PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
SILVER = ROOT / "data" / "silver"
GOLD = ROOT / "data" / "gold"

GOLD.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# SPARK CONFIGURATION - LOW MEMORY
# --------------------------------------------------

os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

spark = (
    SparkSession.builder
    .appName("RetailGoldAnalytics")
    .master("local[1]")
    .config("spark.driver.memory", "768m")
    .config("spark.sql.shuffle.partitions", "1")
    .config("spark.default.parallelism", "1")
    .config("spark.ui.enabled", "false")
    .config("spark.driver.host", "127.0.0.1")
    .config("spark.sql.adaptive.enabled", "false")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")


# --------------------------------------------------
# LOAD SILVER DATA
# --------------------------------------------------

print("=" * 60)
print("RETAIL GOLD ANALYTICS TRANSFORMATION")
print("=" * 60)

customers = spark.read.parquet(str(SILVER / "customers.parquet"))
products = spark.read.parquet(str(SILVER / "products.parquet"))
orders = spark.read.parquet(str(SILVER / "orders.parquet"))
order_items = spark.read.parquet(str(SILVER / "order_items.parquet"))
payments = spark.read.parquet(str(SILVER / "payments.parquet"))


# --------------------------------------------------
# GOLD TABLE 1: SALES SUMMARY
# --------------------------------------------------

print("\n1. Creating gold_sales_summary...")

sales_summary = orders.agg(
    F.countDistinct("order_id").alias("total_orders"),
    F.countDistinct("customer_id").alias("unique_customers"),
    F.round(F.sum("total_amount"), 2).alias("total_revenue"),
    F.round(F.avg("total_amount"), 2).alias("average_order_value"),
    F.round(F.min("total_amount"), 2).alias("minimum_order_value"),
    F.round(F.max("total_amount"), 2).alias("maximum_order_value")
)

sales_summary = sales_summary.withColumn(
    "generated_at",
    F.current_timestamp()
)

sales_summary.toPandas().to_parquet(
    GOLD / "gold_sales_summary.parquet",
    engine="pyarrow",
    compression="snappy",
    index=False,
    coerce_timestamps="us",
    allow_truncated_timestamps=True
)


# --------------------------------------------------
# GOLD TABLE 2: PRODUCT PERFORMANCE
# --------------------------------------------------

print("\n2. Creating gold_product_performance...")

product_sales = (
    order_items
    .groupBy("product_id")
    .agg(
        F.sum("quantity").alias("units_sold"),
        F.countDistinct("order_id").alias("total_orders"),
        F.round(F.sum("line_total"), 2).alias("total_revenue"),
        F.round(F.avg("unit_price"), 2).alias("average_selling_price")
    )
)

product_performance = (
    products
    .join(product_sales, on="product_id", how="left")
    .fillna({
        "units_sold": 0,
        "total_orders": 0,
        "total_revenue": 0.0
    })
    .withColumn(
        "profit_estimate",
        F.round(
            F.col("total_revenue") -
            (F.col("units_sold") * F.col("cost_price")),
            2
        )
    )
    .orderBy(F.desc("total_revenue"))
)

product_performance.toPandas().to_parquet(
    GOLD / "gold_product_performance.parquet",
    engine="pyarrow",
    compression="snappy",
    index=False,
    coerce_timestamps="us",
    allow_truncated_timestamps=True
)


# --------------------------------------------------
# GOLD TABLE 3: CUSTOMER ANALYTICS
# --------------------------------------------------

print("\n3. Creating gold_customer_analytics...")

customer_orders = (
    orders
    .groupBy("customer_id")
    .agg(
        F.countDistinct("order_id").alias("total_orders"),
        F.round(F.sum("total_amount"), 2).alias("total_spent"),
        F.round(F.avg("total_amount"), 2).alias("average_order_value"),
        F.max("order_date").alias("last_order_date")
    )
)

customer_analytics = (
    customers
    .join(customer_orders, on="customer_id", how="left")
    .fillna({
        "total_orders": 0,
        "total_spent": 0.0
    })
    .withColumn(
        "customer_value_segment",
        F.when(F.col("total_spent") >= 100000, "HIGH VALUE")
         .when(F.col("total_spent") >= 25000, "MEDIUM VALUE")
         .when(F.col("total_spent") > 0, "LOW VALUE")
         .otherwise("NO PURCHASE")
    )
    .orderBy(F.desc("total_spent"))
)

customer_analytics.toPandas().to_parquet(
    GOLD / "gold_customer_analytics.parquet",
    engine="pyarrow",
    compression="snappy",
    index=False,
    coerce_timestamps="us",
    allow_truncated_timestamps=True
)


# --------------------------------------------------
# GOLD TABLE 4: DAILY SALES
# --------------------------------------------------

print("\n4. Creating gold_daily_sales...")

daily_sales = (
    orders
    .withColumn(
        "sales_date",
        F.to_date("order_date")
    )
    .groupBy("sales_date")
    .agg(
        F.countDistinct("order_id").alias("total_orders"),
        F.countDistinct("customer_id").alias("unique_customers"),
        F.round(F.sum("total_amount"), 2).alias("total_revenue"),
        F.round(F.avg("total_amount"), 2).alias("average_order_value")
    )
    .orderBy("sales_date")
)

daily_sales.toPandas().to_parquet(
    GOLD / "gold_daily_sales.parquet",
    engine="pyarrow",
    compression="snappy",
    index=False,
    coerce_timestamps="us",
    allow_truncated_timestamps=True
)


# --------------------------------------------------
# GOLD TABLE 5: PAYMENT ANALYTICS
# --------------------------------------------------

print("\n5. Creating gold_payment_analytics...")

payment_analytics = (
    payments
    .groupBy("payment_method", "payment_status")
    .agg(
        F.countDistinct("payment_id").alias("total_payments"),
        F.round(F.sum("payment_amount"), 2).alias("total_payment_amount"),
        F.round(F.avg("payment_amount"), 2).alias("average_payment_amount")
    )
    .orderBy("payment_method", "payment_status")
)

payment_analytics.toPandas().to_parquet(
    GOLD / "gold_payment_analytics.parquet",
    engine="pyarrow",
    compression="snappy",
    index=False,
    coerce_timestamps="us",
    allow_truncated_timestamps=True
)


# --------------------------------------------------
# GOLD VALIDATION REPORT
# --------------------------------------------------

print("\n6. Validating Gold tables...")

table_files = {
    "gold_sales_summary": "gold_sales_summary.parquet",
    "gold_product_performance": "gold_product_performance.parquet",
    "gold_customer_analytics": "gold_customer_analytics.parquet",
    "gold_daily_sales": "gold_daily_sales.parquet",
    "gold_payment_analytics": "gold_payment_analytics.parquet"
}

report = {
    "pipeline": "Retail Gold Analytics Transformation",
    "processed_at": datetime.now(UTC).isoformat(),
    "tables": []
}

for table_name, filename in table_files.items():
    path = GOLD / filename

    check_df = pd.read_parquet(path)
    record_count = len(check_df)

    report["tables"].append({
        "table": table_name,
        "records": record_count,
        "file_size_bytes": path.stat().st_size,
        "status": "SUCCESS" if record_count > 0 else "FAILED"
    })

    print(f"{table_name}: {record_count} records")

report["total_tables"] = len(report["tables"])
report["successful_tables"] = sum(
    1 for table in report["tables"]
    if table["status"] == "SUCCESS"
)

report_path = GOLD / "gold_quality_report.json"

with open(report_path, "w", encoding="utf-8") as file:
    json.dump(report, file, indent=4, default=str)

print("\n" + "=" * 60)
print("GOLD PIPELINE COMPLETED")
print("=" * 60)
print(f"Gold tables: {report['total_tables']}")
print(f"Successful tables: {report['successful_tables']}")
print(f"Quality report: {report_path}")

spark.stop()
