
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP_DIR))

from query_router import route_question


def test_business_overview():
    result = route_question("What is our total revenue?")

    assert result["tool"] == "get_business_overview"
    assert result["intent"] == "business_overview"
    assert result["arguments"] == {}


def test_top_products():
    result = route_question("Show me the top 5 products")

    assert result["tool"] == "get_top_products"
    assert result["arguments"]["limit"] == 5


def test_top_products_default_limit():
    result = route_question("Show me the top products")

    assert result["arguments"]["limit"] == 10


def test_top_products_limit_maximum():
    result = route_question("Show me the top 100 products")

    assert result["arguments"]["limit"] == 50


def test_customer_segments():
    result = route_question(
        "Which customer segment spends the most?"
    )

    assert result["tool"] == "get_customer_segments"
    assert result["intent"] == "customer_segments"


def test_category_performance():
    result = route_question(
        "Which category has the highest revenue?"
    )

    assert result["tool"] == "get_category_performance"
    assert result["intent"] == "category_performance"


def test_daily_sales():
    result = route_question("Show daily sales trends")

    assert result["tool"] == "get_daily_sales"
    assert result["arguments"]["limit"] == 30


def test_unsupported_question():
    result = route_question("What is the weather today?")

    assert result["tool"] is None
    assert result["intent"] == "unknown"


def test_question_case_and_whitespace():
    result = route_question("   WHAT IS OUR TOTAL REVENUE?   ")

    assert result["tool"] == "get_business_overview"


def test_product_limit_below_minimum():
    result = route_question("Show the top 0 products")

    assert result["arguments"]["limit"] == 1


def test_product_without_explicit_number():
    result = route_question("Show popular products")

    assert result["tool"] == "get_top_products"
    assert result["arguments"]["limit"] == 10


def test_product_keyword_alternative():
    result = route_question("Show the best laptop products")

    assert result["tool"] == "get_top_products"


def test_customer_keyword_alternative():
    result = route_question("Show VIP customers")

    assert result["tool"] == "get_customer_segments"


def test_category_keyword_alternative():
    result = route_question("Show electronics performance")

    assert result["tool"] == "get_category_performance"


def test_daily_sales_keyword_alternative():
    result = route_question("Show recent sales")

    assert result["tool"] == "get_daily_sales"


def test_daily_sales_custom_limit_10():
    result = route_question("Show me the last 10 days of sales")
    assert result["tool"] == "get_daily_sales"
    assert result["arguments"]["limit"] == 10


def test_daily_sales_custom_limit_7():
    result = route_question("Show daily sales for the last 7 days")
    assert result["arguments"]["limit"] == 7


def test_daily_sales_custom_limit_30():
    result = route_question("Show sales for the past 30 days")
    assert result["arguments"]["limit"] == 30


def test_daily_sales_default_limit():
    result = route_question("Show daily sales trends")
    assert result["arguments"]["limit"] == 30


def test_daily_sales_limit_maximum():
    result = route_question("Show daily sales for the last 500 days")
    assert result["arguments"]["limit"] == 365