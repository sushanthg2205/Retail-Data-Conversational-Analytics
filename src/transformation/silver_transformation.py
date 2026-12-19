
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

# --------------------------------------------------
# PATHS AND ENVIRONMENT
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
BRONZE = ROOT / "data" / "bronze"
SILVER = ROOT / "data" / "silver"
QUARANTINE = SILVER / "quarantine"

SILVER.mkdir(parents=True, exist_ok=True)
QUARANTINE.mkdir(parents=True, exist_ok=True)

os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

# --------------------------------------------------
# LOW-MEMORY SPARK CONFIGURATION
# --------------------------------------------------

spark = (
    SparkSession.builder
    .master("local[1]")
    .appName("RetailSilverPipeline")
    .config("spark.driver.memory", "768m")
    .config("spark.sql.shuffle.partitions", "1")
    .config("spark.default.parallelism", "1")
    .config("spark.ui.enabled", "false")
    .config("spark.driver.host", "127.0.0.1")
    .config("spark.sql.adaptive.enabled", "false")
    .config(
        "spark.sql.warehouse.dir",
        (ROOT / "spark-warehouse").as_uri()
    )
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

report = []


# --------------------------------------------------
# COMMON FUNCTIONS
# --------------------------------------------------

def read_bronze(name):
    path = BRONZE / f"{name}.parquet"

    if not path.exists():
        raise FileNotFoundError(path)

    return spark.read.parquet(str(path))


def clean_strings(df):
    for name, dtype in df.dtypes:
        if dtype == "string":
            df = df.withColumn(name, F.trim(F.col(name)))
    return df



def process_dataset(name, raw, key, invalid_condition):
    """
    Deduplicate and validate using Spark.
    Write Parquet locally using PyArrow to avoid
    Windows winutils permission dependencies.
    """

    import shutil

    source_count = raw.count()

    deduplicated = raw.dropDuplicates([key])
    deduplicated_count = deduplicated.count()

    duplicate_count = source_count - deduplicated_count

    invalid = deduplicated.filter(invalid_condition)
    valid = deduplicated.filter(~invalid_condition)

    rejected_count = invalid.count()

    silver_output = SILVER / f"{name}.parquet"
    quarantine_output = QUARANTINE / f"{name}_invalid.parquet"

    # Convert to Pandas and write with PyArrow.
    # These datasets are small enough for this local approach.

    for df, output in [
        (valid, silver_output),
        (invalid, quarantine_output)
    ]:
        pandas_df = df.toPandas()

        if output.is_dir():
            shutil.rmtree(output)
        elif output.exists():
            output.unlink()

        pandas_df.to_parquet(
    output,
    engine="pyarrow",
    compression="snappy",
    index=False,
    coerce_timestamps="us",
    allow_truncated_timestamps=True
)
        del pandas_df

    silver_count = valid.count()

    report.append({
        "dataset": name,
        "bronze_records": source_count,
        "silver_records": silver_count,
        "rejected_records": rejected_count,
        "duplicates_removed": duplicate_count,
        "status": "SUCCESS"
    })

    print(
        f"{name}: Bronze={source_count}, "
        f"Silver={silver_count}, "
        f"Rejected={rejected_count}, "
        f"Duplicates={duplicate_count}"
    )

    return spark.read.parquet(str(silver_output))

# --------------------------------------------------
# 1. CUSTOMERS
# --------------------------------------------------

def transform_customers():

    print("\n1. Processing customers...")

    df = clean_strings(read_bronze("customers"))

    df = (
        df
        .withColumn("phone", F.col("phone").cast("string"))
        .withColumn("postal_code", F.col("postal_code").cast("string"))
        .withColumn("email", F.lower("email"))
        .withColumn("country", F.upper("country"))
        .withColumn(
            "registration_date",
            F.to_timestamp("registration_date")
        )
        .withColumn("created_at", F.to_timestamp("created_at"))
        .withColumn("silver_processed_at", F.current_timestamp())
    )

    invalid = (
        F.col("customer_id").isNull()
        | (F.col("customer_id") == "")
        | F.col("email").isNull()
        | (F.col("email") == "")
        | (~F.col("email").contains("@"))
    )

    return process_dataset(
        "customers", df, "customer_id", invalid
    )


# --------------------------------------------------
# 2. PRODUCTS
# --------------------------------------------------

def transform_products():

    print("\n2. Processing products...")

    df = clean_strings(read_bronze("products"))

    df = (
        df
        .withColumn("category", F.upper("category"))
        .withColumn("product_type", F.upper("product_type"))
        .withColumn("brand", F.initcap("brand"))
        .withColumn("unit_price", F.col("unit_price").cast("double"))
        .withColumn("cost_price", F.col("cost_price").cast("double"))
        .withColumn(
            "stock_quantity",
            F.col("stock_quantity").cast("integer")
        )
        .withColumn("created_at", F.to_timestamp("created_at"))
        .withColumn("silver_processed_at", F.current_timestamp())
    )

    invalid = (
        F.col("product_id").isNull()
        | (F.col("product_id") == "")
        | F.col("product_name").isNull()
        | F.col("unit_price").isNull()
        | (F.col("unit_price") <= 0)
        | F.col("cost_price").isNull()
        | (F.col("cost_price") < 0)
        | (F.col("cost_price") > F.col("unit_price"))
        | F.col("stock_quantity").isNull()
        | (F.col("stock_quantity") < 0)
    )

    return process_dataset(
        "products", df, "product_id", invalid
    )


# --------------------------------------------------
# 3. ORDERS
# --------------------------------------------------

def transform_orders(customers):

    print("\n3. Processing orders...")

    df = clean_strings(read_bronze("orders"))

    df = (
        df
        .withColumn("order_status", F.upper("order_status"))
        .withColumn("currency", F.upper("currency"))
        .withColumn("subtotal", F.col("subtotal").cast("double"))
        .withColumn("shipping_fee", F.col("shipping_fee").cast("double"))
        .withColumn("tax_amount", F.col("tax_amount").cast("double"))
        .withColumn("total_amount", F.col("total_amount").cast("double"))
        .withColumn("order_date", F.to_timestamp("order_date"))
        .withColumn("updated_at", F.to_timestamp("updated_at"))
        .withColumn("silver_processed_at", F.current_timestamp())
    )

    valid_customers = customers.select("customer_id").distinct()

    df = df.join(
        valid_customers,
        on="customer_id",
        how="left_semi"
    )

    invalid = (
        F.col("order_id").isNull()
        | (F.col("order_id") == "")
        | F.col("total_amount").isNull()
        | (F.col("total_amount") <= 0)
        | F.col("subtotal").isNull()
        | (F.col("subtotal") < 0)
        | F.col("tax_amount").isNull()
        | (F.col("tax_amount") < 0)
        | F.col("shipping_fee").isNull()
        | (F.col("shipping_fee") < 0)
        | F.col("order_date").isNull()
    )

    return process_dataset(
        "orders", df, "order_id", invalid
    )


# --------------------------------------------------
# 4. ORDER ITEMS
# --------------------------------------------------

def transform_order_items(orders, products):

    print("\n4. Processing order items...")

    df = clean_strings(read_bronze("order_items"))

    df = (
        df
        .withColumn("quantity", F.col("quantity").cast("integer"))
        .withColumn("unit_price", F.col("unit_price").cast("double"))
        .withColumn(
            "discount_percent",
            F.col("discount_percent").cast("double")
        )
        .withColumn(
            "discount_amount",
            F.col("discount_amount").cast("double")
        )
        .withColumn("line_total", F.col("line_total").cast("double"))
        .withColumn("silver_processed_at", F.current_timestamp())
    )

    valid_orders = orders.select("order_id").distinct()
    valid_products = products.select("product_id").distinct()

    df = df.join(
        valid_orders, on="order_id", how="left_semi"
    )

    df = df.join(
        valid_products, on="product_id", how="left_semi"
    )

    invalid = (
        F.col("order_item_id").isNull()
        | F.col("quantity").isNull()
        | (F.col("quantity") <= 0)
        | F.col("unit_price").isNull()
        | (F.col("unit_price") <= 0)
        | F.col("discount_percent").isNull()
        | (F.col("discount_percent") < 0)
        | (F.col("discount_percent") > 100)
        | F.col("line_total").isNull()
        | (F.col("line_total") < 0)
    )

    return process_dataset(
        "order_items", df, "order_item_id", invalid
    )


# --------------------------------------------------
# 5. PAYMENTS
# --------------------------------------------------

def transform_payments(orders):

    print("\n5. Processing payments...")

    df = clean_strings(read_bronze("payments"))

    df = (
        df
        .withColumn("payment_method", F.upper("payment_method"))
        .withColumn("payment_status", F.upper("payment_status"))
        .withColumn("currency", F.upper("currency"))
        .withColumn(
            "payment_amount",
            F.col("payment_amount").cast("double")
        )
        .withColumn("payment_date", F.to_timestamp("payment_date"))
        .withColumn("created_at", F.to_timestamp("created_at"))
        .withColumn("silver_processed_at", F.current_timestamp())
    )

    valid_orders = orders.select("order_id").distinct()

    df = df.join(
        valid_orders,
        on="order_id",
        how="left_semi"
    )

    invalid = (
        F.col("payment_id").isNull()
        | (F.col("payment_id") == "")
        | F.col("payment_amount").isNull()
        | (F.col("payment_amount") <= 0)
        | F.col("payment_method").isNull()
        | F.col("payment_status").isNull()
    )

    return process_dataset(
        "payments", df, "payment_id", invalid
    )


# --------------------------------------------------
# MAIN PIPELINE
# --------------------------------------------------

def main():

    print("=" * 55)
    print("RETAIL SILVER DATA TRANSFORMATION")
    print("=" * 55)

    try:

        customers = transform_customers()
        products = transform_products()
        orders = transform_orders(customers)
        transform_order_items(orders, products)
        transform_payments(orders)

        summary = {
            "pipeline": "Retail Silver Transformation",
            "processed_at": datetime.now(
                UTC
            ).isoformat(),
            "total_bronze_records": sum(
                x["bronze_records"] for x in report
            ),
            "total_silver_records": sum(
                x["silver_records"] for x in report
            ),
            "total_rejected_records": sum(
                x["rejected_records"] for x in report
            ),
            "datasets": report
        }

        report_file = SILVER / "silver_quality_report.json"

        with open(report_file, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=4)

        print("\n" + "=" * 55)
        print("SILVER PIPELINE COMPLETED SUCCESSFULLY")
        print("=" * 55)

        print("Bronze records:", summary["total_bronze_records"])
        print("Silver records:", summary["total_silver_records"])
        print("Rejected records:", summary["total_rejected_records"])
        print("Quality report:", report_file)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
