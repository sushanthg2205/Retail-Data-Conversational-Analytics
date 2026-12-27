# Retail Data Conversational Analytics

An end-to-end retail data engineering and conversational analytics platform built using Python, PySpark, Parquet, DuckDB, FastMCP and Streamlit.

The project demonstrates how raw retail data can be transformed into trusted analytics datasets, processed with Change Data Capture (CDC), and explored through an interactive dashboard and conversational analytics assistant.

## 1. Business Problem

Retail businesses generate large volumes of customer, product, order and payment data. Analyzing this information across multiple datasets can be time-consuming and difficult.

This project addresses that problem by building a data pipeline that:
- Integrates retail data from multiple sources.
- Validates and transforms raw datasets.
- Maintains Bronze, Silver and Gold data layers.
- Processes customer, product and order changes using CDC.
- Generates business-ready analytics.
- Allows users to explore business insights through a conversational interface.

## 2. Project Architecture

```mermaid
flowchart TD
    A[Retail Data Sources<br/>CSV and JSON] --> B[Python Data Generator]
    B --> C[Bronze Layer<br/>Raw Parquet]
    C --> D[Silver Layer<br/>Data Cleaning and Validation]
    D --> E[Gold Layer<br/>Business Analytics]
    D --> F[CDC Processing]
    F --> E
    E --> G[DuckDB Analytics]
    G --> H[FastMCP Server]
    H --> I[Conversational Analytics Assistant]
    G --> J[Streamlit Dashboard]
    I --> J
```

## 3. Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Processing | PySpark, Pandas |
| Storage | CSV, JSON, Parquet |
| Data Architecture | Bronze, Silver, Gold |
| Change Data Capture | Python-based CDC |
| Analytics | DuckDB, SQL |
| Tool Integration | FastMCP |
| Dashboard | Streamlit |
| Visualization | Plotly |
| Testing | Pytest, Ruff |
| Cloud-oriented Design | AWS S3, Glue and Athena concepts |

## 4. Data Pipeline

The project implements a multi-layer data engineering pipeline.

**Bronze Layer**
- Ingests raw retail datasets.
- Stores data in Parquet format.
- Preserves source data for downstream processing.

**Silver Layer**
- Performs data validation and cleaning.
- Handles duplicate and invalid records.
- Separates rejected records into quarantine storage.

**Gold Layer**
- Produces business-ready analytical datasets.
- Generates sales, product, customer, daily sales and payment analytics.
- Supports dashboard reporting and SQL queries.

## 5. Dataset Overview

The project uses generated retail datasets:

| Dataset | Records |
|---|---:|
| Customers | 1,000 |
| Products | 200 |
| Orders | 10,000 |
| Order Items | 20,000 |
| Payments | 10,000 |

The datasets are included in the repository to support local execution and reproducibility.

## 6. Change Data Capture (CDC)

Implemented a CDC workflow to demonstrate how data changes can be processed.

Features:
- Insert, update and delete events.
- CDC event generation for customers, orders and products.
- State management using checkpoints.
- Prevention of duplicate event processing.
- Refreshing Gold analytics after CDC processing.

The project processed a demonstration batch of 9 CDC events.

## 7. Business Analytics

The Gold layer supports the following business insights:

- Total revenue and order performance.
- Daily revenue trends.
- Top-performing products.
- Category-wise revenue.
- Customer segmentation.
- Payment analytics.

### Demonstration Results

| Business Metric | Result |
|---|---:|
| Total Revenue | ₹176.72 Cr |
| Total Orders | 10,000 |
| Unique Customers | 1,000 |
| Average Order Value | ₹176,724 |
| Product Categories | 6 |

*Results are based on the generated demonstration dataset.*

## 8. Conversational Analytics Assistant

The project includes a conversational interface built using Streamlit and FastMCP.

Users can ask business questions in natural language, such as:

- Show the business overview.
- Show the top 5 products by revenue.
- Show customer segments.
- Show category performance.
- Show the last 10 days of sales.

The application routes supported questions to predefined analytics tools and displays the returned results.

**Implementation note:** The current assistant uses deterministic keyword-based query routing and tool execution. It is not an LLM-backed generative AI application.

## 9. Dashboard Screenshots

### Executive Dashboard Overview
![Dashboard Overview](screenshots/01_dashboard_overview.png)

### Sales Analytics
![Sales Analytics](screenshots/02_sales_analytics.png)

### Product Analytics
![Product Analytics](screenshots/03_product_analytics.png)

### Customer Analytics
![Customer Analytics](screenshots/04_customer_analytics.png)

### Payment Analytics
![Payment Analytics](screenshots/05_payment_analytics.png)

### Conversational Analytics Assistant
![Conversational Analytics](screenshots/06_conversational_analytics.png)

## 10. Project Structure

```text
Retail-Data-Conversational-Analytics/
│
├── app/
│   ├── streamlit_app.py
│   ├── conversational_engine.py
│   ├── dashboard_logic.py
│   └── query_router.py
│
├── data/
│   ├── raw/
│   ├── bronze/
│   ├── silver/
│   ├── gold/
│   ├── cdc/
│   └── analytics/
│
├── src/
│   ├── ingestion/
│   ├── transformation/
│   ├── incremental/
│   ├── analytics/
│   └── orchestration/
│
├── mcp_server/
├── athena/
│   └── queries/
├── tests/
├── requirements.txt
└── README.md
```

## 11. Local Installation and Execution

### Prerequisites
- Python 3.11
- Java 17 (for PySpark)
- Git

### Clone the repository

```bash
git clone https://github.com/sushanthg2205/Retail-Data-Conversational-Analytics.git

cd Retail-Data-Conversational-Analytics
```

### Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
python -m pip install --upgrade pip

pip install -r requirements.txt
```

### Run the Streamlit application

```powershell
python -m streamlit run app/streamlit_app.py
```

Open the local URL displayed in the terminal.

The repository includes generated datasets and processed outputs for local demonstration.

## 12. Testing and Code Quality

The project includes automated tests covering:

- Conversational query routing.
- Dashboard business logic.
- Gold data validation.
- MCP server functionality.
- Pipeline orchestration.

**Latest test results: 51 tests passed.**

Ruff code quality checks also passed for the configured project modules.

Run the tests:

```powershell
python -m pytest -v
```

Run the configured lint checks:

```powershell
ruff check app/streamlit_app.py src/analytics/run_analytics.py src/orchestration/retail_pipeline.py src/transformation tests mcp_server
```

## 13. AWS Implementation and Deployment Scope

This project follows AWS-oriented data engineering concepts, including S3-style storage, Glue-style ETL processing and Athena-style SQL analytics.

However, the current implementation was completed locally because an AWS account was not available.

| Cloud Concept | Current Local Implementation |
|---|---|
| Amazon S3 | Local filesystem storage |
| AWS Glue ETL | PySpark transformations |
| Amazon Athena | DuckDB SQL analytics |
| AWS orchestration | Python-based pipeline orchestration |

**Important:** No actual AWS infrastructure was provisioned or deployed. The project demonstrates these data engineering concepts through local implementations.

## 14. Key Skills Demonstrated

Python • SQL • PySpark • DuckDB • Parquet • Data Engineering • ETL Pipelines • Data Quality • CDC • Incremental Processing • Data Lake Architecture • Bronze/Silver/Gold • FastMCP • Streamlit • Plotly • Pytest • Git • GitHub

## 15. Author

**Sushanth Gundati**

GitHub: https://github.com/sushanthg2205

LinkedIn: https://www.linkedin.com/in/sushanth-reddy114703276/

---

**Project:** Retail Data Conversational Analytics

**Focus:** AI Data Engineering | Retail Analytics | Data Pipelines | Conversational Analytics
