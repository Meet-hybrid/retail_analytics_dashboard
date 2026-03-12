# 🛒 Retail Analytics Dashboard

> A production-grade Python analytics system that processes retail sales data and renders a multi-chart performance dashboard — inspired by telecom trade partner operations.

---

## 📋 Table of Contents

- [Architecture](#architecture)
- [Folder Structure](#folder-structure)
- [Features](#features)
- [Setup & Installation](#setup--installation)
- [Running the Project](#running-the-project)
- [Output Charts](#output-charts)
- [Data Model](#data-model)
- [Skills Demonstrated](#skills-demonstrated)

---

## Architecture

The project follows a **layered clean architecture** separating concerns into three distinct layers:

```
┌─────────────────────────────────────────────────────────┐
│                    main.py (Entry Point)                │
│         Orchestrates pipeline, prints console output    │
├─────────────────────────────────────────────────────────┤
│               dashboard.py (Visualisation Layer)        │
│         Consumes domain models → renders Matplotlib     │
├─────────────────────────────────────────────────────────┤
│             data_processor.py (Data / ETL Layer)        │
│       CSV ingestion → Pandas cleaning → Aggregation     │
├─────────────────────────────────────────────────────────┤
│                  models.py (Domain Layer)               │
│        SalesRecord, AgentPerformance, summaries         │
├─────────────────────────────────────────────────────────┤
│                data/sales_data.csv (Data Source)        │
└─────────────────────────────────────────────────────────┘
```

**Key design decisions:**

| Principle | Implementation |
|-----------|---------------|
| Single Responsibility | Each module has one job (load, model, visualise) |
| OOP with Dataclasses | Domain models use `@dataclass` with typed attributes and computed `@property` methods |
| Separation of Concerns | Visualisation layer knows nothing about CSV parsing; data layer knows nothing about charts |
| Fail-fast validation | `DataLoadError` raised immediately on missing columns or unreadable files |
| Extensibility | Add new chart by adding one method to `RetailDashboard`; swap CSV for DB by replacing `DataProcessor._load()` |

---

## Folder Structure

```
retail_analytics/
│
├── main.py                  # Entry point — orchestrates full pipeline
├── models.py                # Domain models (OOP dataclasses)
├── data_processor.py        # ETL: load, clean, aggregate data
├── dashboard.py             # Visualisation: 7 Matplotlib charts
│
├── data/
│   └── sales_data.csv       # Sample dataset (90 transactions, 8 agents)
│
├── outputs/                 # Generated chart PNGs (auto-created)
│   ├── 00_executive_summary.png
│   ├── 01_monthly_revenue.png
│   ├── 02_agent_rankings.png
│   ├── 03_category_distribution.png
│   ├── 04_top_products.png
│   ├── 05_regional_performance.png
│   └── 06_customer_type_breakdown.png
│
├── requirements.txt
└── README.md
```

---

## Features

- **Automated ETL pipeline** — loads CSV, validates schema, cleans data, parses to domain objects
- **OOP domain models** — `SalesRecord`, `AgentPerformance`, `MonthlyRevenueSummary`, `CategorySummary`
- **7 publication-quality charts:**
  - Executive Summary Dashboard (multi-panel KPI overview)
  - Monthly Revenue Trend (combo bar + line)
  - Agent Performance Rankings (dual horizontal bar)
  - Product Category Distribution (donut + bar)
  - Top Products by Revenue & Units
  - Regional Performance (grouped bar with dual axis)
  - Customer Type Breakdown (stacked bar)
- **Console KPI report** — formatted table of all key metrics
- **Structured logging** — timestamped logs throughout the pipeline

---

## Setup & Installation

### Prerequisites

- Python 3.9 or higher
- pip

### Install dependencies

```bash
# Clone or download the project
cd retail_analytics

# Install required packages
pip install -r requirements.txt
```

### requirements.txt

```
pandas>=2.0.0
matplotlib>=3.7.0
numpy>=1.24.0
```

---

## Running the Project

```bash
python main.py
```

The pipeline will:
1. Load `data/sales_data.csv`
2. Clean and validate all rows
3. Print the KPI summary table to your terminal
4. Print the agent rankings table to your terminal
5. Generate and save 7 chart PNG files to `outputs/`

**Expected terminal output:**

```
══════════════════════════════════════════════════════════
  RETAIL ANALYTICS DASHBOARD  —  KPI SUMMARY
══════════════════════════════════════════════════════════
  Total Transactions                                 90
  Total Gross Revenue                  ₦     28,529,500
  Total Net Revenue                    ₦     27,855,150
  ...
══════════════════════════════════════════════════════════
```

### Using your own data

Replace `data/sales_data.csv` with your own CSV. The file must include these columns:

| Column | Type | Description |
|--------|------|-------------|
| `transaction_id` | string | Unique transaction ID |
| `date` | YYYY-MM-DD | Transaction date |
| `agent_id` | string | Agent identifier |
| `agent_name` | string | Agent full name |
| `region` | string | Sales region |
| `product_category` | string | Product category |
| `product_name` | string | Product name |
| `units_sold` | integer | Quantity sold |
| `unit_price` | float | Price per unit |
| `discount_pct` | float | Discount percentage (0–100) |
| `customer_id` | string | Customer identifier |
| `customer_type` | string | Corporate / Individual / SME |

---

## Output Charts

| File | Description |
|------|-------------|
| `00_executive_summary.png` | Single-page KPI overview with 4 mini-charts |
| `01_monthly_revenue.png` | Monthly gross vs net revenue bar + transaction line |
| `02_agent_rankings.png` | Agent revenue and transaction volume side-by-side |
| `03_category_distribution.png` | Donut and bar chart of category revenue share |
| `04_top_products.png` | Top 10 products by revenue and units sold |
| `05_regional_performance.png` | Revenue and transactions grouped by region |
| `06_customer_type_breakdown.png` | Monthly stacked bar by Corporate/Individual/SME |

---

## Data Model

```python
@dataclass
class SalesRecord:
    transaction_id: str
    date: date
    agent_id: str
    agent_name: str
    region: str
    product_category: str
    product_name: str
    units_sold: int
    unit_price: float
    discount_pct: float
    customer_id: str
    customer_type: str

    @property
    def net_revenue(self) -> float: ...   # gross - discount
    @property
    def gross_revenue(self) -> float: ... # units * price

@dataclass
class AgentPerformance:
    agent_id: str
    agent_name: str
    region: str
    total_transactions: int
    total_net_revenue: float
    unique_customers: int
    ...
    @property
    def avg_transaction_value(self) -> float: ...
    @property
    def discount_rate(self) -> float: ...
```

---

## Skills Demonstrated

### Data Engineering
- Schema validation and fail-fast error handling
- Multi-step data cleaning pipeline (nulls, type coercion, duplicates, date parsing)
- Pandas aggregation: `groupby`, `pivot_table`, `agg`, multi-index operations

### Software Engineering
- Clean layered architecture (data → domain → visualisation → entry point)
- OOP with Python dataclasses, typed attributes, and computed properties
- Custom exception class (`DataLoadError`) for clean error propagation
- Structured logging throughout the pipeline
- `pathlib.Path` for cross-platform file handling

### Data Visualisation
- Matplotlib subplots, GridSpec, twin axes
- Combo charts (bar + line), donut charts, stacked bars, grouped bars
- Consistent design system (colour palette, typography, spacing)
- Dual-axis charts with independent formatters

### Domain Knowledge
- Retail/telecom KPI modelling (gross revenue, net revenue, discount rate, ATv)
- Agent performance ranking
- Customer segmentation (Corporate / SME / Individual)
- Regional sales analysis

---

## Author

Built as a demonstration of data analytics and software engineering best practices.
