
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GOLD_DIR = PROJECT_ROOT / "data" / "gold"


@pytest.fixture(scope="module")
def sales():
    return pd.read_parquet(
        GOLD_DIR / "gold_sales_summary.parquet"
    )


@pytest.fixture(scope="module")
def products():
    return pd.read_parquet(
        GOLD_DIR / "gold_product_performance.parquet"
    )


@pytest.fixture(scope="module")
def customers():
    return pd.read_parquet(
        GOLD_DIR / "gold_customer_analytics.parquet"
    )


@pytest.fixture(scope="module")
def daily():
    return pd.read_parquet(
        GOLD_DIR / "gold_daily_sales.parquet"
    )


@pytest.fixture(scope="module")
def payments():
    return pd.read_parquet(
        GOLD_DIR / "gold_payment_analytics.parquet"
    )


def test_gold_files_exist():
    expected_files = [
        "gold_sales_summary.parquet",
        "gold_product_performance.parquet",
        "gold_customer_analytics.parquet",
        "gold_daily_sales.parquet",
        "gold_payment_analytics.parquet",
    ]

    for filename in expected_files:
        assert (GOLD_DIR / filename).is_file()


def test_sales_summary(sales):
    assert len(sales) == 1
    assert sales.iloc[0]["total_orders"] == 10000
    assert sales.iloc[0]["unique_customers"] == 1000
    assert sales.iloc[0]["total_revenue"] > 0
    assert sales.iloc[0]["average_order_value"] > 0


def test_product_analytics(products):
    assert len(products) == 200
    assert products["product_id"].is_unique
    assert products["total_revenue"].notna().all()
    assert (products["total_revenue"] >= 0).all()


def test_customer_analytics(customers):
    assert len(customers) == 1000
    assert customers["customer_id"].is_unique
    assert customers["customer_segment"].notna().all()
    assert customers["total_spent"].notna().all()


def test_daily_sales(daily):
    assert len(daily) > 0
    assert daily["sales_date"].notna().all()
    assert daily["total_orders"].sum() == 10000
    assert daily["total_revenue"].notna().all()


def test_payment_analytics(payments):
    assert len(payments) > 0
    assert payments["payment_method"].notna().all()
    assert payments["total_payments"].sum() == 9999
    assert payments["total_payment_amount"].notna().all()

def test_top_product_has_highest_revenue(products):
    top_product = products.loc[
        products["total_revenue"].idxmax()
    ]

    assert top_product["product_name"] == "Jacket Model 41"
    assert top_product["total_revenue"] == pytest.approx(
        19733562.00
    )
