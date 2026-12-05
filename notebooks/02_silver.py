# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Silver: clean and deduplicate

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from sales_pipeline.transforms import clean_sales  # noqa: E402

# COMMAND ----------

catalog = dbutils.widgets.get("catalog")  # noqa: F821
schema = dbutils.widgets.get("schema")  # noqa: F821

bronze = spark.table(f"{catalog}.{schema}.bronze_sales")  # noqa: F821
silver = clean_sales(bronze)
silver.write.mode("overwrite").saveAsTable(f"{catalog}.{schema}.silver_sales")
print(f"Wrote {silver.count()} rows to {catalog}.{schema}.silver_sales")
