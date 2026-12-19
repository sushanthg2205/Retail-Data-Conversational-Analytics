
import pandas as pd

from app.dashboard_logic import (
    format_records,
    format_response,
    get_category_revenue,
    get_customer_segment_summary,
    get_payment_summary,
    get_top_products,
)


def test_format_records():
    data = [
        {
            "product_name": "Laptop",
            "total_revenue": 150000.0
        }
    ]

    result = format_records(data, "get_top_products")

    assert "Laptop" in result
    assert "150,000.00" in result
    assert "get_top_products" in result


def test_format_records_empty_data():
    result = format_records([], "get_top_products")

    assert "Analytics result:" in result


def test_format_response_business_overview():
    response = {
        "status": "success",
        "intent": "business_overview",
        "tool": "get_business_overview",
        "data": {
            "total_revenue": 1767236417.52,
            "total_orders": 10000,
            "unique_customers": 1000,
            "average_order_value": 176723.64
        }
    }

    result = format_response(response)

    assert "Total Revenue" in result
    assert "10,000" in result
    assert "1,000" in result


def test_format_response_error():
    response = {
        "status": "error",
        "message": "Analytics service unavailable"
    }

    assert format_response(response) == "Analytics service unavailable"


def test_get_top_products():
    products = pd.DataFrame({
        "product_name": ["A", "B", "C"],
        "total_revenue": [1000, 3000, 2000]
    })

    result = get_top_products(products, 2)

    assert len(result) == 2
    assert result.iloc[0]["product_name"] == "B"
    assert result.iloc[1]["product_name"] == "C"


def test_get_customer_segment_summary():
    customers = pd.DataFrame({
        "customer_id": ["C1", "C2", "C3", "C4"],
        "customer_segment": [
            "Regular", "Regular", "Premium", "Premium"
        ],
        "total_spent": [1000, 2000, 5000, 7000]
    })

    result = get_customer_segment_summary(customers)

    assert len(result) == 2

    regular = result[
        result["customer_segment"] == "Regular"
    ].iloc[0]

    assert regular["customer_count"] == 2
    assert regular["total_spending"] == 3000
    assert regular["average_spending"] == 1500


def test_get_payment_summary():
    payments = pd.DataFrame({
        "payment_method": ["UPI", "UPI", "CARD"],
        "total_payment_amount": [1000, 2000, 3000],
        "total_payments": [1, 2, 1]
    })

    result = get_payment_summary(payments)

    upi = result[
        result["payment_method"] == "UPI"
    ].iloc[0]

    assert upi["total_amount"] == 3000
    assert upi["total_payments"] == 3


def test_get_category_revenue():
    products = pd.DataFrame({
        "category": ["Fashion", "Electronics", "Fashion"],
        "total_revenue": [1000, 5000, 2000]
    })

    result = get_category_revenue(products)

    assert len(result) == 2
    assert result.iloc[0]["category"] == "Electronics"
    assert result.iloc[0]["total_revenue"] == 5000
    assert result.iloc[1]["total_revenue"] == 3000



def test_format_records_dictionary_result():
    data = {
        "result": [
            {
                "product_name": "Laptop",
                "total_revenue": 250000.0
            }
        ]
    }

    result = format_records(data, "get_top_products")

    assert "Laptop" in result
    assert "250,000.00" in result


def test_format_response_generic_success():
    response = {
        "status": "success",
        "intent": "top_products",
        "tool": "get_top_products",
        "data": [
            {
                "product_name": "Laptop",
                "total_revenue": 250000.0
            }
        ]
    }

    result = format_response(response)

    assert "Laptop" in result
    assert "get_top_products" in result
    assert "250,000.00" in result

