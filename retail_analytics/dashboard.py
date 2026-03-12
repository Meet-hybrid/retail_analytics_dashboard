"""
dashboard.py
------------
Visualisation layer for the Retail Analytics Dashboard.

Consumes pre-aggregated domain model objects from DataProcessor and
renders six publication-quality charts using Matplotlib.

Charts produced
---------------
1. Monthly Revenue Trend       – line + bar combo chart
2. Agent Performance Rankings  – horizontal bar chart
3. Product Category Distribution – donut chart
4. Top Products by Revenue     – horizontal bar chart
5. Regional Performance        – choropleth-style bar chart
6. Customer Type Breakdown     – stacked bar chart
"""

import logging
import os
from pathlib import Path
from typing import List, Optional

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.gridspec import GridSpec

from data_processor import DataProcessor
from models import AgentPerformance, CategorySummary, MonthlyRevenueSummary

logger = logging.getLogger(__name__)

# ── Design constants ────────────────────────────────────────────────────────
PALETTE_PRIMARY   = ["#2563EB", "#3B82F6", "#60A5FA", "#93C5FD", "#BFDBFE"]
PALETTE_ACCENT    = ["#059669", "#10B981", "#34D399", "#6EE7B7", "#A7F3D0"]
PALETTE_WARM      = ["#DC2626", "#F97316", "#F59E0B", "#84CC16", "#06B6D4"]
PALETTE_COOL      = ["#7C3AED", "#8B5CF6", "#A78BFA", "#C4B5FD", "#DDD6FE"]
BACKGROUND_COLOR  = "#F8FAFC"
CARD_COLOR        = "#FFFFFF"
TEXT_PRIMARY      = "#1E293B"
TEXT_SECONDARY    = "#64748B"
GRID_COLOR        = "#E2E8F0"
FONT_FAMILY       = "DejaVu Sans"

plt.rcParams.update({
    "font.family":       FONT_FAMILY,
    "text.color":        TEXT_PRIMARY,
    "axes.labelcolor":   TEXT_SECONDARY,
    "xtick.color":       TEXT_SECONDARY,
    "ytick.color":       TEXT_SECONDARY,
    "axes.spines.top":   False,
    "axes.spines.right": False,
    "axes.grid":         True,
    "grid.color":        GRID_COLOR,
    "grid.linewidth":    0.8,
    "figure.facecolor":  BACKGROUND_COLOR,
    "axes.facecolor":    CARD_COLOR,
})


def _fmt_naira(value: float, millions: bool = True) -> str:
    """Format a number as ₦ Millions or plain thousands."""
    if millions:
        return f"₦{value / 1_000_000:.1f}M"
    return f"₦{value:,.0f}"


def _add_value_labels(ax, bars, fmt_fn=None, fontsize=8, color=TEXT_PRIMARY, pad=3):
    """Attach text labels to bar patches."""
    for bar in bars:
        w = bar.get_width()
        h = bar.get_height()
        if w > 0:  # horizontal bar
            label = fmt_fn(w) if fmt_fn else f"{w:,.0f}"
            ax.text(w + pad, bar.get_y() + h / 2, label,
                    va="center", ha="left", fontsize=fontsize, color=color)
        else:      # vertical bar
            label = fmt_fn(h) if fmt_fn else f"{h:,.0f}"
            ax.text(bar.get_x() + bar.get_width() / 2, h + pad, label,
                    va="bottom", ha="center", fontsize=fontsize, color=color)


class RetailDashboard:
    """
    Orchestrates the creation of all dashboard charts.

    Parameters
    ----------
    processor : DataProcessor
        A fully initialised DataProcessor with clean data loaded.
    output_dir : str
        Directory where chart PNG files will be saved.
    """

    def __init__(self, processor: DataProcessor, output_dir: str = "outputs") -> None:
        self.processor = processor
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Dashboard initialised – output directory: %s", self.output_dir)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def render_all(self) -> List[str]:
        """
        Generate all six charts and save them to output_dir.
        Returns a list of saved file paths.
        """
        paths = [
            self.chart_monthly_revenue(),
            self.chart_agent_rankings(),
            self.chart_category_distribution(),
            self.chart_top_products(),
            self.chart_regional_performance(),
            self.chart_customer_type_breakdown(),
            self.chart_executive_summary(),
        ]
        logger.info("All %d charts saved to %s", len(paths), self.output_dir)
        return paths

    # ------------------------------------------------------------------
    # Individual charts
    # ------------------------------------------------------------------

    def chart_monthly_revenue(self) -> str:
        """Combo line + bar chart showing monthly gross vs net revenue."""
        summaries: List[MonthlyRevenueSummary] = self.processor.get_monthly_revenue()
        labels    = [s.month_label    for s in summaries]
        gross     = [s.gross_revenue  for s in summaries]
        net       = [s.net_revenue    for s in summaries]
        x         = np.arange(len(labels))
        width     = 0.38

        fig, ax1 = plt.subplots(figsize=(12, 5))
        fig.patch.set_facecolor(BACKGROUND_COLOR)

        bars1 = ax1.bar(x - width / 2, [g / 1e6 for g in gross],
                        width, label="Gross Revenue", color=PALETTE_PRIMARY[0], alpha=0.85)
        bars2 = ax1.bar(x + width / 2, [n / 1e6 for n in net],
                        width, label="Net Revenue",   color=PALETTE_ACCENT[0], alpha=0.85)

        ax2 = ax1.twinx()
        ax2.plot(x, [s.total_transactions for s in summaries],
                 color=PALETTE_WARM[0], linewidth=2.2, marker="o",
                 markersize=6, label="Transactions", zorder=5)
        ax2.set_ylabel("Transactions", color=PALETTE_WARM[0], fontsize=10)
        ax2.tick_params(axis="y", colors=PALETTE_WARM[0])
        ax2.spines["right"].set_visible(True)
        ax2.spines["right"].set_color(PALETTE_WARM[0])
        ax2.spines["top"].set_visible(False)

        ax1.set_xticks(x)
        ax1.set_xticklabels(labels, rotation=30, ha="right", fontsize=9)
        ax1.set_ylabel("Revenue (₦ Millions)", fontsize=10)
        ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"₦{v:.1f}M"))
        ax1.set_title("📈  Monthly Revenue Trend", fontsize=14, fontweight="bold",
                      pad=14, color=TEXT_PRIMARY)

        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=9)

        plt.tight_layout()
        path = str(self.output_dir / "01_monthly_revenue.png")
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        logger.info("Saved: %s", path)
        return path

    def chart_agent_rankings(self) -> str:
        """Horizontal bar chart ranking agents by net revenue."""
        agents: List[AgentPerformance] = self.processor.get_agent_performances()

        names   = [a.agent_name        for a in agents]
        revenue = [a.total_net_revenue for a in agents]
        txns    = [a.total_transactions for a in agents]

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        fig.patch.set_facecolor(BACKGROUND_COLOR)
        fig.suptitle("🏆  Agent Performance Rankings", fontsize=14, fontweight="bold",
                     color=TEXT_PRIMARY, y=1.01)

        # Revenue bars
        colors = [PALETTE_PRIMARY[min(i, len(PALETTE_PRIMARY) - 1)] for i in range(len(names))]
        bars = ax1.barh(names[::-1], [r / 1e6 for r in revenue[::-1]],
                        color=colors[::-1], edgecolor="white", linewidth=0.5)
        ax1.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"₦{v:.1f}M"))
        ax1.set_xlabel("Net Revenue (₦ Millions)", fontsize=10)
        ax1.set_title("Revenue Ranking", fontsize=12, color=TEXT_SECONDARY)
        for bar in bars:
            w = bar.get_width()
            ax1.text(w + 0.01, bar.get_y() + bar.get_height() / 2,
                     f"₦{w:.2f}M", va="center", ha="left", fontsize=8, color=TEXT_PRIMARY)

        # Transaction bars
        bars2 = ax2.barh(names[::-1], txns[::-1],
                         color=PALETTE_ACCENT[0], edgecolor="white", linewidth=0.5)
        ax2.set_xlabel("Number of Transactions", fontsize=10)
        ax2.set_title("Transaction Volume", fontsize=12, color=TEXT_SECONDARY)
        for bar in bars2:
            w = bar.get_width()
            ax2.text(w + 0.1, bar.get_y() + bar.get_height() / 2,
                     str(int(w)), va="center", ha="left", fontsize=8, color=TEXT_PRIMARY)

        plt.tight_layout()
        path = str(self.output_dir / "02_agent_rankings.png")
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return path

    def chart_category_distribution(self) -> str:
        """Donut chart showing revenue share by product category."""
        cats: List[CategorySummary] = self.processor.get_category_summaries()
        labels   = [c.category          for c in cats]
        revenues = [c.total_net_revenue  for c in cats]
        total    = sum(revenues)

        all_colors = PALETTE_PRIMARY + PALETTE_ACCENT + PALETTE_WARM
        colors = all_colors[: len(labels)]

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
        fig.patch.set_facecolor(BACKGROUND_COLOR)
        fig.suptitle("📦  Product Category Distribution", fontsize=14,
                     fontweight="bold", color=TEXT_PRIMARY, y=1.01)

        # Donut
        wedge_props = {"width": 0.48, "edgecolor": CARD_COLOR, "linewidth": 2.5}
        ax1.pie(revenues, labels=None, colors=colors, wedgeprops=wedge_props,
                startangle=90, pctdistance=0.75,
                autopct=lambda p: f"{p:.1f}%", textprops={"fontsize": 8})
        ax1.text(0, 0, f"₦{total / 1e6:.1f}M\nTotal",
                 ha="center", va="center", fontsize=11, fontweight="bold", color=TEXT_PRIMARY)
        ax1.legend(labels, loc="lower center", bbox_to_anchor=(0.5, -0.18),
                   ncol=2, fontsize=8, frameon=False)
        ax1.set_title("Revenue Share", fontsize=11, color=TEXT_SECONDARY)

        # Bar breakdown
        bars = ax2.barh(labels[::-1], [r / 1e6 for r in revenues[::-1]],
                        color=colors[::-1], edgecolor="white")
        ax2.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"₦{v:.1f}M"))
        ax2.set_xlabel("Net Revenue (₦ Millions)", fontsize=10)
        ax2.set_title("Revenue by Category", fontsize=11, color=TEXT_SECONDARY)
        for bar in bars:
            w = bar.get_width()
            ax2.text(w + 0.01, bar.get_y() + bar.get_height() / 2,
                     f"₦{w:.2f}M", va="center", ha="left", fontsize=8)

        plt.tight_layout()
        path = str(self.output_dir / "03_category_distribution.png")
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return path

    def chart_top_products(self) -> str:
        """Horizontal bar chart of top 10 products by net revenue."""
        df = self.processor.get_top_products(top_n=10)
        products = df["product_name"].tolist()
        revenues = df["net_revenue"].tolist()
        units    = df["units_sold"].tolist()

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        fig.patch.set_facecolor(BACKGROUND_COLOR)
        fig.suptitle("🥇  Top Products Performance", fontsize=14, fontweight="bold",
                     color=TEXT_PRIMARY, y=1.01)

        grad_colors = [PALETTE_COOL[min(i, len(PALETTE_COOL) - 1)] for i in range(len(products))]
        bars1 = ax1.barh(products[::-1], [r / 1e6 for r in revenues[::-1]],
                         color=grad_colors[::-1], edgecolor="white")
        ax1.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"₦{v:.1f}M"))
        ax1.set_xlabel("Net Revenue (₦ Millions)", fontsize=10)
        ax1.set_title("Revenue by Product", fontsize=11, color=TEXT_SECONDARY)
        for bar in bars1:
            w = bar.get_width()
            ax1.text(w + 0.005, bar.get_y() + bar.get_height() / 2,
                     f"₦{w:.2f}M", va="center", ha="left", fontsize=7.5)

        bars2 = ax2.barh(products[::-1], units[::-1],
                         color=PALETTE_WARM[2], edgecolor="white")
        ax2.set_xlabel("Units Sold", fontsize=10)
        ax2.set_title("Units Sold by Product", fontsize=11, color=TEXT_SECONDARY)
        for bar in bars2:
            w = bar.get_width()
            ax2.text(w + 0.1, bar.get_y() + bar.get_height() / 2,
                     str(int(w)), va="center", ha="left", fontsize=7.5)

        plt.tight_layout()
        path = str(self.output_dir / "04_top_products.png")
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return path

    def chart_regional_performance(self) -> str:
        """Grouped bar chart showing revenue and transaction count by region."""
        df = self.processor.get_regional_performance()
        regions  = df["region"].tolist()
        revenues = df["net_revenue"].tolist()
        txns     = df["transactions"].tolist()
        x = np.arange(len(regions))
        width = 0.38

        fig, ax = plt.subplots(figsize=(11, 5))
        fig.patch.set_facecolor(BACKGROUND_COLOR)

        bars1 = ax.bar(x - width / 2, [r / 1e6 for r in revenues],
                       width, label="Net Revenue (₦M)", color=PALETTE_PRIMARY[0], alpha=0.9)
        ax2 = ax.twinx()
        bars2 = ax2.bar(x + width / 2, txns, width,
                        label="Transactions", color=PALETTE_ACCENT[0], alpha=0.9)

        ax.set_xticks(x)
        ax.set_xticklabels(regions, fontsize=10)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"₦{v:.1f}M"))
        ax.set_ylabel("Net Revenue (₦ Millions)", fontsize=10)
        ax2.set_ylabel("Transactions", fontsize=10, color=PALETTE_ACCENT[0])
        ax2.tick_params(axis="y", colors=PALETTE_ACCENT[0])
        ax2.spines["right"].set_visible(True)
        ax2.spines["right"].set_color(PALETTE_ACCENT[0])
        ax2.spines["top"].set_visible(False)
        ax.set_title("🗺️  Regional Performance", fontsize=14, fontweight="bold",
                     pad=14, color=TEXT_PRIMARY)

        lines1, l1 = ax.get_legend_handles_labels()
        lines2, l2 = ax2.get_legend_handles_labels()
        ax.legend(lines1 + lines2, l1 + l2, loc="upper right", fontsize=9)

        plt.tight_layout()
        path = str(self.output_dir / "05_regional_performance.png")
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return path

    def chart_customer_type_breakdown(self) -> str:
        """Stacked bar chart of revenue by customer type per month."""
        df = self.processor.clean_df
        pivot = (
            df.groupby(["month_sort_key", "month_label", "customer_type"])["net_revenue"]
            .sum()
            .reset_index()
            .pivot_table(index=["month_sort_key", "month_label"],
                         columns="customer_type", values="net_revenue", fill_value=0)
            .reset_index()
            .sort_values("month_sort_key")
        )

        months   = pivot["month_label"].tolist()
        cust_cols = [c for c in pivot.columns if c not in ("month_sort_key", "month_label")]
        x = np.arange(len(months))
        colors = [PALETTE_PRIMARY[0], PALETTE_ACCENT[0], PALETTE_WARM[1]]

        fig, ax = plt.subplots(figsize=(12, 5))
        fig.patch.set_facecolor(BACKGROUND_COLOR)

        bottom = np.zeros(len(months))
        for i, col in enumerate(cust_cols):
            vals = pivot[col].values / 1e6
            ax.bar(x, vals, label=col, bottom=bottom,
                   color=colors[i % len(colors)], edgecolor="white", linewidth=0.5)
            bottom += vals

        ax.set_xticks(x)
        ax.set_xticklabels(months, rotation=30, ha="right", fontsize=9)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"₦{v:.1f}M"))
        ax.set_ylabel("Net Revenue (₦ Millions)", fontsize=10)
        ax.set_title("👥  Revenue by Customer Type (Monthly)", fontsize=14,
                     fontweight="bold", pad=14, color=TEXT_PRIMARY)
        ax.legend(title="Customer Type", fontsize=9, title_fontsize=9)

        plt.tight_layout()
        path = str(self.output_dir / "06_customer_type_breakdown.png")
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return path

    def chart_executive_summary(self) -> str:
        """
        Single-page KPI summary dashboard combining four mini-charts:
        monthly revenue, agent rankings, category donut, and KPI cards.
        """
        kpis    = self.processor.get_summary_kpis()
        agents  = self.processor.get_agent_performances()
        cats    = self.processor.get_category_summaries()
        monthly = self.processor.get_monthly_revenue()

        fig = plt.figure(figsize=(18, 11), facecolor=BACKGROUND_COLOR)
        gs  = GridSpec(3, 4, figure=fig, hspace=0.45, wspace=0.38)

        # ── KPI Cards row ──────────────────────────────────────────────
        kpi_items = [
            ("Total Net Revenue",   _fmt_naira(kpis["total_net_revenue"]), PALETTE_PRIMARY[0]),
            ("Transactions",        f"{kpis['total_transactions']:,}",     PALETTE_ACCENT[0]),
            ("Active Agents",       f"{int(kpis['unique_agents'])}",       PALETTE_WARM[1]),
            ("Avg Order Value",     _fmt_naira(kpis["avg_transaction_value"], millions=False),
             PALETTE_COOL[0]),
        ]
        for i, (title, val, color) in enumerate(kpi_items):
            ax = fig.add_subplot(gs[0, i])
            ax.set_facecolor(CARD_COLOR)
            ax.text(0.5, 0.62, val, ha="center", va="center", fontsize=20,
                    fontweight="bold", color=color, transform=ax.transAxes)
            ax.text(0.5, 0.28, title, ha="center", va="center", fontsize=9,
                    color=TEXT_SECONDARY, transform=ax.transAxes)
            for spine in ax.spines.values():
                spine.set_edgecolor(color)
                spine.set_linewidth(2)
            ax.set_xticks([])
            ax.set_yticks([])

        # ── Monthly Revenue (row 1, cols 0-1) ─────────────────────────
        ax_rev = fig.add_subplot(gs[1, :2])
        months  = [s.month_label   for s in monthly]
        net_rev = [s.net_revenue   for s in monthly]
        x = np.arange(len(months))
        ax_rev.bar(x, [n / 1e6 for n in net_rev], color=PALETTE_PRIMARY[0], alpha=0.85)
        ax_rev.plot(x, [n / 1e6 for n in net_rev], color=PALETTE_WARM[0],
                    linewidth=2, marker="o", markersize=5, zorder=5)
        ax_rev.set_xticks(x)
        ax_rev.set_xticklabels(months, rotation=30, ha="right", fontsize=7.5)
        ax_rev.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"₦{v:.0f}M"))
        ax_rev.set_title("Monthly Net Revenue", fontsize=11, color=TEXT_SECONDARY)

        # ── Agent Rankings (row 1, cols 2-3) ──────────────────────────
        ax_ag = fig.add_subplot(gs[1, 2:])
        top5_agents  = agents[:5]
        ag_names     = [a.agent_name        for a in top5_agents]
        ag_revenues  = [a.total_net_revenue for a in top5_agents]
        colors_ag    = PALETTE_COOL[:5]
        ax_ag.barh(ag_names[::-1], [r / 1e6 for r in ag_revenues[::-1]],
                   color=colors_ag[::-1], edgecolor="white")
        ax_ag.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"₦{v:.1f}M"))
        ax_ag.set_title("Top 5 Agents by Revenue", fontsize=11, color=TEXT_SECONDARY)

        # ── Category Donut (row 2, cols 0-1) ──────────────────────────
        ax_cat = fig.add_subplot(gs[2, :2])
        cat_labels   = [c.category         for c in cats]
        cat_revenues = [c.total_net_revenue for c in cats]
        all_colors   = PALETTE_PRIMARY + PALETTE_ACCENT + PALETTE_WARM
        wedge_props  = {"width": 0.48, "edgecolor": CARD_COLOR, "linewidth": 2}
        ax_cat.pie(cat_revenues, labels=cat_labels, colors=all_colors[:len(cat_labels)],
                   wedgeprops=wedge_props, startangle=90,
                   autopct=lambda p: f"{p:.0f}%", textprops={"fontsize": 7.5},
                   pctdistance=0.75)
        ax_cat.set_title("Revenue by Category", fontsize=11, color=TEXT_SECONDARY)
        total = sum(cat_revenues)
        ax_cat.text(0, 0, f"₦{total / 1e6:.1f}M", ha="center", va="center",
                    fontsize=10, fontweight="bold", color=TEXT_PRIMARY)

        # ── Regional bar (row 2, cols 2-3) ────────────────────────────
        ax_reg = fig.add_subplot(gs[2, 2:])
        reg_df   = self.processor.get_regional_performance()
        reg_names = reg_df["region"].tolist()
        reg_rev   = reg_df["net_revenue"].tolist()
        ax_reg.barh(reg_names[::-1], [r / 1e6 for r in reg_rev[::-1]],
                    color=PALETTE_ACCENT[0], edgecolor="white")
        ax_reg.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"₦{v:.1f}M"))
        ax_reg.set_title("Revenue by Region", fontsize=11, color=TEXT_SECONDARY)

        fig.suptitle("🛒  Retail Analytics – Executive Dashboard", fontsize=17,
                     fontweight="bold", color=TEXT_PRIMARY, y=0.98)

        path = str(self.output_dir / "00_executive_summary.png")
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        logger.info("Saved executive summary: %s", path)
        return path
