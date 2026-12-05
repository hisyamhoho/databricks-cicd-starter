"""Pure transformation logic for the sales pipeline.

Keeping the logic here (instead of inside notebooks) means we can
unit-test it locally and in CI without a Databricks workspace.
"""

from datetime import date

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    DateType,
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)

RAW_SCHEMA = StructType(
    [
        StructField("order_id", StringType(), True),
        StructField("order_date", DateType(), True),
        StructField("customer", StringType(), True),
        StructField("product", StringType(), True),
        StructField("quantity", IntegerType(), True),
        StructField("unit_price", DoubleType(), True),
    ]
)


def generate_sample_sales(spark: SparkSession) -> DataFrame:
    """Create a small, deliberately messy raw dataset (the 'bronze' input)."""
    rows = [
        ("O-001", date(2026, 1, 1), "alice", "laptop", 1, 1200.0),
        ("O-002", date(2026, 1, 1), "bob", "mouse", 2, 25.0),
        ("O-003", date(2026, 1, 2), "carol", "monitor", 1, 300.0),
        ("O-003", date(2026, 1, 2), "carol", "monitor", 1, 300.0),  # duplicate
        ("O-004", date(2026, 1, 2), "dave", "keyboard", None, 80.0),  # missing qty
        ("O-005", date(2026, 1, 3), "erin", "laptop", -1, 1200.0),  # bad qty
        ("O-006", date(2026, 1, 3), "frank", "mouse", 3, 25.0),
    ]
    return spark.createDataFrame(rows, schema=RAW_SCHEMA)


def clean_sales(df: DataFrame) -> DataFrame:
    """Bronze -> Silver: drop bad rows, remove duplicates, add total_amount."""
    return (
        df.dropna(subset=["order_id", "order_date", "quantity", "unit_price"])
        .filter(F.col("quantity") > 0)
        .dropDuplicates(["order_id"])
        .withColumn("total_amount", F.round(F.col("quantity") * F.col("unit_price"), 2))
    )


def daily_revenue(df: DataFrame) -> DataFrame:
    """Silver -> Gold: revenue and order count per day."""
    return (
        df.groupBy("order_date")
        .agg(
            F.round(F.sum("total_amount"), 2).alias("revenue"),
            F.countDistinct("order_id").alias("orders"),
        )
        .orderBy("order_date")
    )
