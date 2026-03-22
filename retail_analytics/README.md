# Retail Analytics Dashboard

Built this to practice data engineering and visualisation in Python. You feed it a sales CSV, it cleans the data, runs it through a pipeline, and spits out 7 charts plus a KPI summary in the terminal. Inspired by how telecom trade partners track agent performance.

---

## How it works
```
main.py  →  data_processor.py  →  models.py  →  dashboard.py
```

Each layer has one job. The data layer knows nothing about charts. The visualisation layer knows nothing about CSV parsing. `main.py` just ties it all together.

---

## Structure
```
retail_analytics/
├── main.py              # runs the full pipeline
├── models.py            # SalesRecord, AgentPerformance, etc.
├── data_processor.py    # loads, cleans, and aggregates the CSV
├── dashboard.py         # generates all 7 charts
├── data/
│   └── sales_data.csv   # sample dataset (90 transactions, 8 agents)
└── outputs/             # charts saved here automatically
```

---

## Setup

Python 3.9+ required.
```bash
cd retail_analytics
pip install -r requirements.txt
```
```
pandas>=2.0.0
matplotlib>=3.7.0
numpy>=1.24.0
```

---

## Run it
```bash
python main.py
```

It will clean the data, print a KPI table to your terminal, and save 7 chart PNGs to `outputs/`.
```
══════════════════════════════════════════════════════════
  RETAIL ANALYTICS DASHBOARD  —  KPI SUMMARY
══════════════════════════════════════════════════════════
  Total Transactions                                 90
  Total Gross Revenue                  ₦     28,529,500
  Total Net Revenue                    ₦     27,855,150
══════════════════════════════════════════════════════════
```

---

## Charts generated

- `00_executive_summary.png` — KPI overview, 4 panels
- `01_monthly_revenue.png` — gross vs net revenue, bar + line
- `02_agent_rankings.png` — revenue and volume per agent
- `03_category_distribution.png` — donut + bar by category
- `04_top_products.png` — top 10 by revenue and units
- `05_regional_performance.png` — grouped bar, dual axis
- `06_customer_type_breakdown.png` — Corporate / SME / Individual monthly

---

## Using your own data

Swap out `data/sales_data.csv` with your own file. It needs these columns:

| Column | Type |
|--------|------|
| `transaction_id` | string |
| `date` | YYYY-MM-DD |
| `agent_id` / `agent_name` | string |
| `region` | string |
| `product_category` / `product_name` | string |
| `units_sold` | integer |
| `unit_price` / `discount_pct` | float |
| `customer_id` / `customer_type` | string |

---

## License
MIT
