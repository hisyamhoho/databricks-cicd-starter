# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Bronze: ingest raw sales data

# COMMAND ----------

import os
import sys

# Make the src/ folder importable (the bundle uploads the whole repo to the workspace)
sys.path.append(os.path.abspath("../src"))

from sales_pipeline.transforms import generate_sample_sales  # noqa: E402

# COMMAND ----------

catalog = dbutils.widgets.get("catalog")  # noqa: F821 (dbutils exists on Databricks)
schema = dbutils.widgets.get("schema")  # noqa: F821

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}")  # noqa: F821

# COMMAND ----------

bronze = generate_sample_sales(spark)  # noqa: F821
bronze.write.mode("overwrite").saveAsTable(f"{catalog}.{schema}.bronze_sales")
print(f"Wrote {bronze.count()} rows to {catalog}.{schema}.bronze_sales")
