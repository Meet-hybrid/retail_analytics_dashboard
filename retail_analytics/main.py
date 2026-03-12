"""
main.py
-------
Entry point for the Retail Analytics Dashboard.

Orchestrates the full pipeline:
  1. Configure logging
  2. Load and process data via DataProcessor
  3. Print KPI summary to console
  4. Render all charts via RetailDashboard
  5. Report saved file paths
"""

import logging
import os
import sys
from pathlib import Path

from data_processor import DataProcessor, DataLoadError
from dashboard import RetailDashboard


# ── Logging configuration ──────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── Configuration ──────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
DATA_PATH  = BASE_DIR / "data" / "sales_data.csv"
OUTPUT_DIR = BASE_DIR / "outputs"


def print_kpi_banner(kpis: dict) -> None:
    """Pretty-print KPI summary to stdout."""
    width = 58
    print("\n" + "═" * width)
    print("  🛒  RETAIL ANALYTICS DASHBOARD  —  KPI SUMMARY")
    print("═" * width)
    rows = [
        ("Total Transactions",      f"{int(kpis['total_transactions']):,}"),
        ("Total Gross Revenue",     f"₦{kpis['total_gross_revenue']:>15,.0f}"),
        ("Total Net Revenue",       f"₦{kpis['total_net_revenue']:>15,.0f}"),
        ("Total Discount Given",    f"₦{kpis['total_discount_given']:>15,.0f}"),
        ("Total Units Sold",        f"{int(kpis['total_units_sold']):,}"),
        ("Avg Transaction Value",   f"₦{kpis['avg_transaction_value']:>15,.0f}"),
        ("Active Sales Agents",     f"{int(kpis['unique_agents'])}"),
        ("Unique Customers",        f"{int(kpis['unique_customers'])}"),
        ("Regions Covered",         f"{int(kpis['unique_regions'])}"),
    ]
    for label, value in rows:
        print(f"  {label:<26} {value:>26}")
    print("═" * width + "\n")


def print_agent_table(processor: DataProcessor) -> None:
    """Print agent performance table to stdout."""
    agents = processor.get_agent_performances()
    print("  🏆  AGENT PERFORMANCE RANKINGS")
    print("  " + "-" * 70)
    header = f"  {'Rank':<5} {'Agent':<18} {'Region':<16} {'Net Revenue':>14} {'Txns':>6} {'Customers':>10}"
    print(header)
    print("  " + "-" * 70)
    for rank, agent in enumerate(agents, start=1):
        print(
            f"  {rank:<5} {agent.agent_name:<18} {agent.region:<16} "
            f"₦{agent.total_net_revenue:>13,.0f} {agent.total_transactions:>6} "
            f"{agent.unique_customers:>10}"
        )
    print()


def main() -> None:
    logger.info("Starting Retail Analytics Dashboard")

    # ── 1. Load and process data ───────────────────────────────────────────
    try:
        processor = DataProcessor(str(DATA_PATH))
    except DataLoadError as exc:
        logger.error("Failed to load data: %s", exc)
        sys.exit(1)

    # ── 2. Console output ──────────────────────────────────────────────────
    kpis = processor.get_summary_kpis()
    print_kpi_banner(kpis)
    print_agent_table(processor)

    # ── 3. Render charts ───────────────────────────────────────────────────
    dashboard = RetailDashboard(processor, output_dir=str(OUTPUT_DIR))
    logger.info("Generating charts…")
    saved_paths = dashboard.render_all()

    # ── 4. Summary ─────────────────────────────────────────────────────────
    print("  📊  CHARTS SAVED")
    print("  " + "-" * 50)
    chart_titles = {
        "00_executive_summary.png":      "Executive Summary Dashboard",
        "01_monthly_revenue.png":        "Monthly Revenue Trend",
        "02_agent_rankings.png":         "Agent Performance Rankings",
        "03_category_distribution.png":  "Category Distribution",
        "04_top_products.png":           "Top Products by Revenue",
        "05_regional_performance.png":   "Regional Performance",
        "06_customer_type_breakdown.png":"Customer Type Breakdown",
    }
    for path in saved_paths:
        fname = Path(path).name
        title = chart_titles.get(fname, fname)
        print(f"  ✅  {title:<35}  →  {path}")

    print(f"\n  All charts saved to: {OUTPUT_DIR.resolve()}\n")
    logger.info("Dashboard generation complete.")


if __name__ == "__main__":
    main()
