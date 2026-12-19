
"""
Retail Data Conversational Analytics - MCP Server

Exposes approved retail analytics tools using DuckDB.
"""

from pathlib import Path

import duckdb
from fastmcp import FastMCP

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
GOLD_DIR = PROJECT_ROOT / "data" / "gold"

# Initialize MCP server
mcp = FastMCP("Retail Analytics Server")


def execute_query(query: str) -> list[dict]:
    """Execute a read-only analytics query and return records."""
    con = duckdb.connect(database=":memory:")

    try:
        result = con.execute(query).fetchdf()
        return result.to_dict(orient="records")
    finally:
        con.close()


@mcp.tool()
def get_business_overview() -> dict:
    """Get total orders, customers, revenue, and average order value."""

    path = (GOLD_DIR / "gold_sales_summary.parquet").as_posix()

    query = f"""
        SELECT
            total_orders,
            unique_customers,
            total_revenue,
            average_order_value,
            minimum_order_value,
            maximum_order_value
        FROM read_parquet('{path}')
    """

    records = execute_query(query)
    return records[0] if records else {}


@mcp.tool()
def get_top_products(limit: int = 10) -> list[dict]:
    """Get the best-selling products ranked by revenue."""

    limit = max(1, min(limit, 50))
    path = (GOLD_DIR / "gold_product_performance.parquet").as_posix()

    query = f"""
        SELECT
            product_id,
            product_name,
            category,
            units_sold,
            total_revenue,
            profit_estimate
        FROM read_parquet('{path}')
        ORDER BY total_revenue DESC
        LIMIT {limit}
    """

    return execute_query(query)


@mcp.tool()
def get_customer_segments() -> list[dict]:
    """Get customer counts and average spending by customer segment."""

    path = (GOLD_DIR / "gold_customer_analytics.parquet").as_posix()

    query = f"""
        SELECT
            customer_segment,
            COUNT(*) AS customer_count,
            ROUND(AVG(total_spent), 2) AS average_customer_spending
        FROM read_parquet('{path}')
        GROUP BY customer_segment
        ORDER BY customer_count DESC
    """

    return execute_query(query)


@mcp.tool()
def get_category_performance() -> list[dict]:
    """Get revenue, distinct order count, and units sold by category."""

    items_path = (
        PROJECT_ROOT / "data" / "silver" / "order_items.parquet"
    ).as_posix()

    products_path = (
        PROJECT_ROOT / "data" / "silver" / "products.parquet"
    ).as_posix()

    query = f"""
        SELECT
            p.category,
            ROUND(SUM(oi.line_total), 2) AS category_revenue,
            COUNT(DISTINCT oi.order_id) AS category_orders,
            SUM(oi.quantity) AS total_units_sold
        FROM read_parquet('{items_path}') oi
        JOIN read_parquet('{products_path}') p
            ON oi.product_id = p.product_id
        GROUP BY p.category
        ORDER BY category_revenue DESC
    """

    return execute_query(query)


@mcp.tool()
def get_daily_sales(limit: int = 30) -> list[dict]:
    """Get recent daily sales records."""

    limit = max(1, min(limit, 365))
    path = (GOLD_DIR / "gold_daily_sales.parquet").as_posix()

    query = f"""
        SELECT
                        CAST(sales_date AS VARCHAR) AS sales_date,
            total_orders,
            unique_customers,
            total_revenue,
            average_order_value
        FROM read_parquet('{path}')
        ORDER BY sales_date DESC
        LIMIT {limit}
    """

    return execute_query(query)


if __name__ == "__main__":
    import sys
    print("Starting Retail Analytics MCP Server...", file=sys.stderr)
    mcp.run()