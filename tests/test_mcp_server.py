
from mcp_server.server import (
    get_business_overview,
    get_category_performance,
    get_customer_segments,
    get_daily_sales,
    get_top_products,
)


def test_business_overview():
    result = get_business_overview()

    assert result["total_orders"] == 10000
    assert result["unique_customers"] == 1000
    assert result["total_revenue"] > 0
    assert result["average_order_value"] > 0


def test_top_products():
    result = get_top_products(limit=5)

    assert len(result) == 5
    assert result[0]["total_revenue"] >= result[-1]["total_revenue"]
    assert "product_name" in result[0]
    assert "total_revenue" in result[0]


def test_top_products_limit_validation():
    result = get_top_products(limit=100)

    assert len(result) == 50


def test_customer_segments():
    result = get_customer_segments()

    assert len(result) > 0
    assert sum(row["customer_count"] for row in result) == 1000
    assert all(row["average_customer_spending"] > 0 for row in result)


def test_category_performance():
    result = get_category_performance()

    assert len(result) == 6
    assert result[0]["category_revenue"] >= result[-1]["category_revenue"]
    assert all(row["category_orders"] > 0 for row in result)
    assert all(row["total_units_sold"] > 0 for row in result)


def test_daily_sales():
    result = get_daily_sales(limit=10)

    assert len(result) == 10
    assert "sales_date" in result[0]
    assert "total_revenue" in result[0]
    assert all(row["total_revenue"] > 0 for row in result)


def test_daily_sales_limit_validation():
    result = get_daily_sales(limit=500)

    assert len(result) == 365
