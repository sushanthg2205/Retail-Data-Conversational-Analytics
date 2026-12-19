
"""
Retail AI Conversational Analytics - Query Router
"""

import re


def route_question(question: str) -> dict:
    """Map retail questions to approved MCP analytics tools."""

    question = question.lower().strip()

    # Business overview
    overview_keywords = [
        "overall", "business overview", "total revenue",
        "total orders", "average order value",
        "business performance", "how is the business",
        "sales overview"
    ]

    # Top products
    product_keywords = [
        "top product", "best product", "best-selling",
        "top selling", "highest selling",
        "product performance", "popular products"
    ]

    # Customer segments
    segment_keywords = [
        "customer segment", "customer segments",
        "customer spending", "vip", "premium customers",
        "regular customers", "customer distribution"
    ]

    # Category performance
    category_keywords = [
        "category", "categories", "fashion", "electronics",
        "sports", "beauty", "home category"
    ]

    # Daily sales
    daily_keywords = [
        "daily sales", "sales by day", "sales trend",
        "daily revenue", "recent sales", "sales date"
    ]

    if any(keyword in question for keyword in overview_keywords):
        return {
            "tool": "get_business_overview",
            "arguments": {},
            "intent": "business_overview"
        }

    if (
        any(keyword in question for keyword in product_keywords)
        or (
            "product" in question
            and any(word in question for word in [
                "top", "best", "selling", "popular"
            ])
        )
    ):
        match = re.search(r"\b(\d+)\b", question)
        limit = int(match.group(1)) if match else 10
        limit = max(1, min(limit, 50))

        return {
            "tool": "get_top_products",
            "arguments": {"limit": limit},
            "intent": "top_products"
        }

    if any(keyword in question for keyword in segment_keywords):
        return {
            "tool": "get_customer_segments",
            "arguments": {},
            "intent": "customer_segments"
        }

    if any(keyword in question for keyword in category_keywords):
        return {
            "tool": "get_category_performance",
            "arguments": {},
            "intent": "category_performance"
        }

    # Extract requested number of days
    daily_match = re.search(
        r"\b(?:last|past|previous)\s+(\d+)\s+days?\b",
        question
    )

    # Also support phrases such as "sales for 10 days"
    if not daily_match and "sales" in question:
        daily_match = re.search(
            r"\b(?:for|show)\s+(\d+)\s+days?\b",
            question
        )

    if (
        any(keyword in question for keyword in daily_keywords)
        or daily_match
    ):
        limit = int(daily_match.group(1)) if daily_match else 30
        limit = max(1, min(limit, 365))

        return {
            "tool": "get_daily_sales",
            "arguments": {"limit": limit},
            "intent": "daily_sales"
        }

    return {
        "tool": None,
        "arguments": {},
        "intent": "unknown"
    }


if __name__ == "__main__":

    test_questions = [
        "What is our total revenue?",
        "Show me the top 5 products",
        "Which customer segment spends the most?",
        "Which category has the highest revenue?",
        "Show daily sales trends",
        "Show me the last 10 days of sales",
        "Show me the last 7 days of sales",
        "Show daily sales for the last 30 days",
        "What is the weather today?"
    ]

    for question in test_questions:
        result = route_question(question)
        print(f"\nQuestion: {question}")
        print(f"Routing result: {result}")
