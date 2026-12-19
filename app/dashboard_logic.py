
import pandas as pd


def format_records(data, tool_name):
    """Convert MCP analytics records into a readable Markdown table."""

    if isinstance(data, dict):
        records = data.get("result", [])
    else:
        records = data

    if not isinstance(records, list) or not records:
        return f"Analytics result:\n{data}"

    frame = pd.DataFrame(records)

    display_names = {
        "product_name": "Product",
        "category": "Category",
        "units_sold": "Units Sold",
        "total_orders": "Orders",
        "total_revenue": "Revenue (INR)",
        "profit_estimate": "Estimated Profit (INR)",
        "customer_segment": "Customer Segment",
        "customer_count": "Customers",
        "total_spending": "Total Spending (INR)",
        "average_spending": "Average Spending (INR)",
        "sales_date": "Date",
        "unique_customers": "Customers",
        "payment_method": "Payment Method",
        "payment_status": "Payment Status",
        "total_payments": "Payments",
        "total_payment_amount": "Payment Amount (INR)",
        "average_payment_amount": "Average Payment (INR)"
    }

    frame = frame.rename(columns=display_names)

    for column in frame.columns:
        if "(INR)" in column:
            frame[column] = frame[column].apply(
                lambda value: f"₹{value:,.2f}"
                if isinstance(value, (int, float))
                else value
            )

    headers = [str(column) for column in frame.columns]

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |"
    ]

    for _, row in frame.iterrows():
        values = [
            str(value).replace("|", "\\|")
            for value in row.tolist()
        ]
        lines.append("| " + " | ".join(values) + " |")

    table = "\n".join(lines)

    return (
        f"**Analytics Tool:** `{tool_name}`\n\n"
        f"**Results:**\n\n{table}"
    )


def format_response(response):
    """Format the chatbot response based on the MCP tool result."""

    if response["status"] != "success":
        return response.get(
            "message",
            "Unable to process the question."
        )

    data = response["data"]
    intent = response["intent"]
    tool_name = response.get("tool", "Unknown")

    if intent == "business_overview":
        return (
            f"**Total Revenue:** ₹{data['total_revenue']:,.2f}\n\n"
            f"**Total Orders:** {data['total_orders']:,}\n\n"
            f"**Customers:** {data['unique_customers']:,}\n\n"
            f"**Average Order Value:** ₹{data['average_order_value']:,.2f}"
        )

    return format_records(data, tool_name)


def get_top_products(products, limit=5):
    """Return products ranked by revenue."""

    return (
        products.nlargest(limit, "total_revenue")
        .sort_values("total_revenue", ascending=False)
        .reset_index(drop=True)
    )


def get_customer_segment_summary(customers):
    """Aggregate customer metrics by segment."""

    return (
        customers.groupby("customer_segment", as_index=False)
        .agg(
            customer_count=("customer_id", "nunique"),
            total_spending=("total_spent", "sum"),
            average_spending=("total_spent", "mean")
        )
    )


def get_payment_summary(payments):
    """Aggregate payment amount and count by method."""

    return (
        payments.groupby("payment_method", as_index=False)
        .agg(
            total_amount=("total_payment_amount", "sum"),
            total_payments=("total_payments", "sum")
        )
    )


def get_category_revenue(products):
    """Calculate total revenue by product category."""

    return (
        products.groupby("category", as_index=False)
        .agg(total_revenue=("total_revenue", "sum"))
        .sort_values("total_revenue", ascending=False)
        .reset_index(drop=True)
    )
