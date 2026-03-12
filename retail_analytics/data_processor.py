"""
data_processor.py
-----------------
Handles all ETL (Extract, Transform, Load) operations:
  - CSV ingestion via Pandas
  - Data validation and cleaning
  - Aggregation into domain model objects (SalesRecord, AgentPerformance, etc.)

This module acts as the data layer; it has no knowledge of visualisation.
"""

import logging
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

from models import AgentPerformance, CategorySummary, MonthlyRevenueSummary, SalesRecord

logger = logging.getLogger(__name__)


class DataLoadError(Exception):
    """Raised when the CSV cannot be loaded or parsed."""


class DataProcessor:
    """
    Responsible for ingesting raw CSV data, cleaning it, and
    transforming it into structured domain model objects.

    Attributes
    ----------
    filepath : Path
        Absolute path to the sales CSV file.
    raw_df : pd.DataFrame
        The raw, unprocessed DataFrame loaded from CSV.
    clean_df : pd.DataFrame
        The cleaned and validated DataFrame ready for aggregation.
    records : List[SalesRecord]
        Parsed list of SalesRecord domain objects.
    """

    REQUIRED_COLUMNS = {
        "transaction_id", "date", "agent_id", "agent_name", "region",
        "product_category", "product_name", "units_sold", "unit_price",
        "discount_pct", "customer_id", "customer_type",
    }

    def __init__(self, filepath: str) -> None:
        self.filepath = Path(filepath)
        self.raw_df: Optional[pd.DataFrame] = None
        self.clean_df: Optional[pd.DataFrame] = None
        self.records: List[SalesRecord] = []

        self._load()
        self._validate()
        self._clean()
        self._parse_records()

    # ------------------------------------------------------------------
    # Private pipeline steps
    # ------------------------------------------------------------------

    def _load(self) -> None:
        """Load the CSV file into a raw DataFrame."""
        if not self.filepath.exists():
            raise DataLoadError(f"File not found: {self.filepath}")
        try:
            self.raw_df = pd.read_csv(self.filepath)
            logger.info("Loaded %d rows from %s", len(self.raw_df), self.filepath)
        except Exception as exc:
            raise DataLoadError(f"Failed to parse CSV: {exc}") from exc

    def _validate(self) -> None:
        """Ensure all required columns are present."""
        missing = self.REQUIRED_COLUMNS - set(self.raw_df.columns)
        if missing:
            raise DataLoadError(f"CSV is missing columns: {missing}")

    def _clean(self) -> None:
        """
        Apply data-cleaning rules:
          - Drop rows with null transaction_id or agent_id
          - Coerce numeric columns; fill NaNs with 0
          - Parse date column
          - Strip whitespace from string columns
          - Remove duplicate transaction_ids
        """
        df = self.raw_df.copy()

        # Strip whitespace
        str_cols = df.select_dtypes(include="object").columns
        df[str_cols] = df[str_cols].apply(lambda c: c.str.strip())

        # Drop rows without key identifiers
        before = len(df)
        df.dropna(subset=["transaction_id", "agent_id"], inplace=True)
        dropped = before - len(df)
        if dropped:
            logger.warning("Dropped %d rows missing transaction_id or agent_id", dropped)

        # Remove duplicates
        df.drop_duplicates(subset=["transaction_id"], keep="first", inplace=True)

        # Coerce numeric columns
        for col in ["units_sold", "unit_price", "discount_pct"]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

        # Clamp discount between 0 and 100
        df["discount_pct"] = df["discount_pct"].clip(0, 100)

        # Parse date
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        invalid_dates = df["date"].isna().sum()
        if invalid_dates:
            logger.warning("Dropping %d rows with unparseable dates", invalid_dates)
            df.dropna(subset=["date"], inplace=True)

        # Derive computed columns for convenience
        df["gross_revenue"] = df["units_sold"] * df["unit_price"]
        df["discount_amount"] = df["gross_revenue"] * (df["discount_pct"] / 100)
        df["net_revenue"] = df["gross_revenue"] - df["discount_amount"]
        df["month_label"] = df["date"].dt.strftime("%b %Y")
        df["month_sort_key"] = df["date"].dt.strftime("%Y-%m")

        self.clean_df = df.reset_index(drop=True)
        logger.info("Clean dataset: %d rows ready for analysis", len(self.clean_df))

    def _parse_records(self) -> None:
        """Convert each DataFrame row into a SalesRecord domain object."""
        records = []
        for _, row in self.clean_df.iterrows():
            rec = SalesRecord(
                transaction_id=str(row["transaction_id"]),
                date=row["date"].date(),
                agent_id=str(row["agent_id"]),
                agent_name=str(row["agent_name"]),
                region=str(row["region"]),
                product_category=str(row["product_category"]),
                product_name=str(row["product_name"]),
                units_sold=int(row["units_sold"]),
                unit_price=float(row["unit_price"]),
                discount_pct=float(row["discount_pct"]),
                customer_id=str(row["customer_id"]),
                customer_type=str(row["customer_type"]),
            )
            records.append(rec)
        self.records = records
        logger.info("Parsed %d SalesRecord objects", len(self.records))

    # ------------------------------------------------------------------
    # Public aggregation methods
    # ------------------------------------------------------------------

    def get_agent_performances(self) -> List[AgentPerformance]:
        """
        Aggregate SalesRecords by agent and return a list of
        AgentPerformance objects sorted by net revenue descending.
        """
        agent_map: Dict[str, AgentPerformance] = {}

        for rec in self.records:
            if rec.agent_id not in agent_map:
                agent_map[rec.agent_id] = AgentPerformance(
                    agent_id=rec.agent_id,
                    agent_name=rec.agent_name,
                    region=rec.region,
                )
            ap = agent_map[rec.agent_id]
            ap.total_transactions += 1
            ap.total_units_sold += rec.units_sold
            ap.total_gross_revenue += rec.gross_revenue
            ap.total_net_revenue += rec.net_revenue
            ap.total_discount_given += rec.discount_amount
            if rec.product_category not in ap.categories_sold:
                ap.categories_sold.append(rec.product_category)

        # Compute unique customers per agent from clean_df
        customer_counts = (
            self.clean_df.groupby("agent_id")["customer_id"].nunique().to_dict()
        )
        for aid, ap in agent_map.items():
            ap.unique_customers = customer_counts.get(aid, 0)

        return sorted(agent_map.values(), key=lambda a: a.total_net_revenue, reverse=True)

    def get_monthly_revenue(self) -> List[MonthlyRevenueSummary]:
        """
        Aggregate net revenue by month and return a chronologically
        sorted list of MonthlyRevenueSummary objects.
        """
        grp = (
            self.clean_df.groupby(["month_sort_key", "month_label"])
            .agg(
                gross_revenue=("gross_revenue", "sum"),
                net_revenue=("net_revenue", "sum"),
                total_transactions=("transaction_id", "count"),
                total_units_sold=("units_sold", "sum"),
            )
            .reset_index()
            .sort_values("month_sort_key")
        )
        summaries = []
        for _, row in grp.iterrows():
            summaries.append(
                MonthlyRevenueSummary(
                    month_label=row["month_label"],
                    month_sort_key=row["month_sort_key"],
                    gross_revenue=float(row["gross_revenue"]),
                    net_revenue=float(row["net_revenue"]),
                    total_transactions=int(row["total_transactions"]),
                    total_units_sold=int(row["total_units_sold"]),
                )
            )
        return summaries

    def get_category_summaries(self) -> List[CategorySummary]:
        """
        Aggregate by product_category and return CategorySummary objects
        sorted by net revenue descending.
        """
        grp = (
            self.clean_df.groupby("product_category")
            .agg(
                total_units=("units_sold", "sum"),
                total_net_revenue=("net_revenue", "sum"),
                transaction_count=("transaction_id", "count"),
            )
            .reset_index()
            .sort_values("total_net_revenue", ascending=False)
        )
        return [
            CategorySummary(
                category=row["product_category"],
                total_units=int(row["total_units"]),
                total_net_revenue=float(row["total_net_revenue"]),
                transaction_count=int(row["transaction_count"]),
            )
            for _, row in grp.iterrows()
        ]

    def get_summary_kpis(self) -> Dict[str, float]:
        """
        Return top-level KPIs as a simple dictionary for the dashboard header.
        """
        df = self.clean_df
        return {
            "total_transactions": len(df),
            "total_gross_revenue": float(df["gross_revenue"].sum()),
            "total_net_revenue": float(df["net_revenue"].sum()),
            "total_units_sold": int(df["units_sold"].sum()),
            "total_discount_given": float(df["discount_amount"].sum()),
            "unique_agents": int(df["agent_id"].nunique()),
            "unique_customers": int(df["customer_id"].nunique()),
            "unique_regions": int(df["region"].nunique()),
            "avg_transaction_value": float(df["net_revenue"].mean()),
        }

    def get_top_products(self, top_n: int = 10) -> pd.DataFrame:
        """Return the top N products by net revenue."""
        return (
            self.clean_df.groupby("product_name")
            .agg(net_revenue=("net_revenue", "sum"), units_sold=("units_sold", "sum"))
            .reset_index()
            .sort_values("net_revenue", ascending=False)
            .head(top_n)
        )

    def get_regional_performance(self) -> pd.DataFrame:
        """Aggregate net revenue and transactions by region."""
        return (
            self.clean_df.groupby("region")
            .agg(
                net_revenue=("net_revenue", "sum"),
                transactions=("transaction_id", "count"),
                units_sold=("units_sold", "sum"),
            )
            .reset_index()
            .sort_values("net_revenue", ascending=False)
        )
