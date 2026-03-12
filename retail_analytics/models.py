"""
models.py
---------
Core data models for the Retail Analytics Dashboard.
Implements OOP principles with dataclasses and typed attributes.
"""

from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class SalesRecord:
    """
    Represents a single sales transaction record.

    Encapsulates all data associated with one retail transaction,
    including agent, product, pricing, and customer information.
    """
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
    customer_type: str  # Corporate | Individual | SME

    @property
    def gross_revenue(self) -> float:
        """Total revenue before discount."""
        return self.units_sold * self.unit_price

    @property
    def discount_amount(self) -> float:
        """Total discount value applied."""
        return self.gross_revenue * (self.discount_pct / 100)

    @property
    def net_revenue(self) -> float:
        """Actual revenue after discount."""
        return self.gross_revenue - self.discount_amount

    @property
    def month_label(self) -> str:
        """Returns a formatted month-year label, e.g. 'Jan 2024'."""
        return self.date.strftime("%b %Y")

    def __repr__(self) -> str:
        return (
            f"SalesRecord(id={self.transaction_id}, agent={self.agent_name}, "
            f"product={self.product_name}, net_revenue=₦{self.net_revenue:,.0f})"
        )


@dataclass
class AgentPerformance:
    """
    Aggregated performance metrics for a single sales agent.

    Computed from a collection of SalesRecord objects; used as
    the primary model for the agent-ranking chart.
    """
    agent_id: str
    agent_name: str
    region: str
    total_transactions: int = 0
    total_units_sold: int = 0
    total_gross_revenue: float = 0.0
    total_net_revenue: float = 0.0
    total_discount_given: float = 0.0
    unique_customers: int = 0
    categories_sold: list = field(default_factory=list)

    @property
    def avg_transaction_value(self) -> float:
        """Average net revenue per transaction."""
        if self.total_transactions == 0:
            return 0.0
        return self.total_net_revenue / self.total_transactions

    @property
    def discount_rate(self) -> float:
        """Overall discount rate as a percentage."""
        if self.total_gross_revenue == 0:
            return 0.0
        return (self.total_discount_given / self.total_gross_revenue) * 100

    @property
    def revenue_rank_label(self) -> str:
        """Human-readable revenue formatted in millions."""
        millions = self.total_net_revenue / 1_000_000
        return f"₦{millions:.2f}M"

    def __repr__(self) -> str:
        return (
            f"AgentPerformance(agent={self.agent_name}, region={self.region}, "
            f"revenue={self.revenue_rank_label}, txns={self.total_transactions})"
        )


@dataclass
class MonthlyRevenueSummary:
    """
    Aggregated revenue data for a single calendar month.
    Used to drive the monthly trend chart.
    """
    month_label: str
    month_sort_key: str          # YYYY-MM for correct chronological sorting
    gross_revenue: float = 0.0
    net_revenue: float = 0.0
    total_transactions: int = 0
    total_units_sold: int = 0

    @property
    def avg_order_value(self) -> float:
        if self.total_transactions == 0:
            return 0.0
        return self.net_revenue / self.total_transactions

    def __repr__(self) -> str:
        return f"MonthlyRevenueSummary(month={self.month_label}, net=₦{self.net_revenue:,.0f})"


@dataclass
class CategorySummary:
    """
    Aggregated sales data by product category.
    Used to drive the category distribution chart.
    """
    category: str
    total_units: int = 0
    total_net_revenue: float = 0.0
    transaction_count: int = 0

    @property
    def revenue_share_label(self) -> str:
        millions = self.total_net_revenue / 1_000_000
        return f"₦{millions:.2f}M"

    def __repr__(self) -> str:
        return f"CategorySummary(category={self.category}, revenue={self.revenue_share_label})"
