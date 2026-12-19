
"""
Retail AI Analytics Copilot
Interactive Streamlit Dashboard
"""

import asyncio
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent

sys.path.insert(0, str(APP_DIR))

from conversational_engine import process_question
from dashboard_logic import (
    format_response,
    get_category_revenue,
    get_customer_segment_summary,
    get_payment_summary,
    get_top_products,
)

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Retail AI Analytics Copilot",
    page_icon="🛒",
    layout="wide"
)

GOLD_DIR = PROJECT_ROOT / "data" / "gold"

# --------------------------------------------------
# STYLING
# --------------------------------------------------

st.markdown(
    """
    <style>
    .main-title {
        font-size: 32px;
        font-weight: 800;
        color: #2563eb;
    }

    .subtitle {
        color: #64748b;
        font-size: 15px;
    }

    [data-testid="stMetric"] {
        background-color: rgba(59, 130, 246, 0.07);
        padding: 18px;
        border-radius: 12px;
        border: 1px solid rgba(59, 130, 246, 0.15);
    }
    </style>
    """,
    unsafe_allow_html=True
)

# --------------------------------------------------
# LOAD GOLD DATA
# --------------------------------------------------

@st.cache_data
def load_gold_data():
    sales = pd.read_parquet(GOLD_DIR / "gold_sales_summary.parquet")
    daily = pd.read_parquet(GOLD_DIR / "gold_daily_sales.parquet")
    products = pd.read_parquet(GOLD_DIR / "gold_product_performance.parquet")
    customers = pd.read_parquet(GOLD_DIR / "gold_customer_analytics.parquet")
    payments = pd.read_parquet(GOLD_DIR / "gold_payment_analytics.parquet")

    return sales, daily, products, customers, payments


try:
    sales, daily, products, customers, payments = load_gold_data()
except (FileNotFoundError, OSError, ValueError) as error:
    st.error(f"Could not load Gold analytics data: {error}")
# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    '<div class="main-title">🛒 Retail AI Analytics Copilot</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'End-to-end retail analytics with conversational AI, '
    'CDC processing and interactive visualizations.'
    '</div>',
    unsafe_allow_html=True
)

st.divider()

# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

with st.sidebar:

    st.title("🛒 Retail Analytics")

    page = st.radio(
        "Navigation",
        [
            "Executive Overview",
            "Product Analytics",
            "Customer Analytics",
            "Payment Analytics",
            "AI Chat Assistant"
        ]
    )

    st.divider()

    st.caption("Data Source: Gold Layer Parquet")
    st.caption("Query Engine: DuckDB")
    st.caption("Tool Integration: FastMCP")

    if st.button("🔄 Refresh Dashboard", use_container_width=True):
        load_gold_data.clear()
        st.rerun()

# --------------------------------------------------
# EXECUTIVE OVERVIEW
# --------------------------------------------------

if page == "Executive Overview":

    st.subheader("📊 Executive Business Overview")

    summary = sales.iloc[0]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Revenue",
        f"₹{summary['total_revenue'] / 10000000:.2f} Cr"
    )

    col2.metric(
        "Total Orders",
        f"{summary['total_orders']:,}"
    )

    col3.metric(
        "Unique Customers",
        f"{summary['unique_customers']:,}"
    )

    col4.metric(
        "Average Order Value",
        f"₹{summary['average_order_value']:,.0f}"
    )

    st.divider()

    st.subheader("📈 Daily Revenue Trend")

    daily_chart = daily.copy()
    daily_chart["sales_date"] = pd.to_datetime(daily_chart["sales_date"])
    daily_chart = daily_chart.sort_values("sales_date")

    fig = px.line(
        daily_chart,
        x="sales_date",
        y="total_revenue",
        markers=True,
        title="Daily Retail Revenue",
        labels={
            "sales_date": "Date",
            "total_revenue": "Revenue (₹)"
        }
    )

    fig.update_layout(
        hovermode="x unified",
        template="plotly_white"
    )

    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("🏆 Top 5 Products")

        top_products = get_top_products(products, 5)

        fig = px.bar(
            top_products.sort_values("total_revenue"),
            x="total_revenue",
            y="product_name",
            orientation="h",
            title="Products by Revenue",
            labels={
                "total_revenue": "Revenue (₹)",
                "product_name": "Product"
            }
        )

        fig.update_layout(template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)

    with col2:

        st.subheader("🛒 Category Revenue")

        category_data = get_category_revenue(products)

        fig = px.pie(
            category_data,
            names="category",
            values="total_revenue",
            hole=0.45,
            title="Revenue Share by Category"
        )

        st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# PRODUCT ANALYTICS
# --------------------------------------------------

elif page == "Product Analytics":

    st.subheader("🏆 Product Performance Analytics")

    top_n = st.slider(
        "Number of products",
        min_value=5,
        max_value=20,
        value=10
    )

    top_products = get_top_products(products, top_n)

    fig = px.bar(
        top_products.sort_values("total_revenue"),
        x="total_revenue",
        y="product_name",
        orientation="h",
        color="category",
        title=f"Top {top_n} Products by Revenue"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Product Performance Table")

    st.dataframe(
        top_products[
            [
                "product_name",
                "category",
                "units_sold",
                "total_orders",
                "total_revenue",
                "profit_estimate"
            ]
        ].sort_values("total_revenue", ascending=False),
        use_container_width=True,
        hide_index=True
    )

# --------------------------------------------------
# CUSTOMER ANALYTICS
# --------------------------------------------------

elif page == "Customer Analytics":

    st.subheader("👥 Customer Analytics")

    segment_data = get_customer_segment_summary(customers)

    col1, col2 = st.columns(2)

    with col1:

        fig = px.pie(
            segment_data,
            names="customer_segment",
            values="customer_count",
            hole=0.45,
            title="Customer Segment Distribution"
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:

        fig = px.bar(
            segment_data,
            x="customer_segment",
            y="average_spending",
            color="customer_segment",
            title="Average Customer Spending",
            labels={
                "average_spending": "Average Spending (₹)",
                "customer_segment": "Segment"
            }
        )

        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Customer Segment Details")

    st.dataframe(
        segment_data,
        use_container_width=True,
        hide_index=True
    )

# --------------------------------------------------
# PAYMENT ANALYTICS
# --------------------------------------------------

elif page == "Payment Analytics":

    st.subheader("💳 Payment Analytics")

    payment_data = get_payment_summary(payments)

    col1, col2 = st.columns(2)

    with col1:

        fig = px.bar(
            payment_data,
            x="payment_method",
            y="total_amount",
            color="payment_method",
            title="Payment Amount by Method",
            labels={
                "total_amount": "Payment Amount (₹)",
                "payment_method": "Payment Method"
            }
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:

        fig = px.pie(
            payment_data,
            names="payment_method",
            values="total_payments",
            hole=0.45,
            title="Payment Count Distribution"
        )

        st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        payment_data,
        use_container_width=True,
        hide_index=True
    )

# --------------------------------------------------
# AI CHAT ASSISTANT
# --------------------------------------------------

elif page == "AI Chat Assistant":

    st.subheader("🤖 Ask Your Retail Data")

    st.write(
        "Ask questions in natural language. "
        "The assistant retrieves answers using approved MCP analytics tools."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    examples = [
        "What is our total revenue?",
        "Show me the top 5 products",
        "Which customer segment spends the most?",
        "Which category has the highest revenue?",
        "Show daily sales trends"
    ]

    with st.expander("Example Questions"):
        for example in examples:
            st.write(f"• {example}")

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.rerun()

    question = st.chat_input("Ask a retail analytics question...")

    if question:

        st.session_state.messages.append(
            {"role": "user", "content": question}
        )

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"), st.spinner("Analyzing retail data..."):
            try:
                response = asyncio.run(
                    process_question(question)
                )
                answer = format_response(response)

            except (RuntimeError, ValueError, OSError) as error:
                answer = f"An error occurred: {error}"

            st.markdown(answer)

        st.session_state.messages.append(
            {"role": "assistant", "content": answer}
        )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Retail AI Analytics Copilot | "
    "Python • PySpark • Parquet • DuckDB • FastMCP • Streamlit"
)
