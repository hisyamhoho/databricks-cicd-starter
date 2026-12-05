# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Gold: daily revenue

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from sales_pipeline.transforms import daily_revenue  # noqa: E402

# COMMAND ----------

catalog = dbutils.widgets.get("catalog")  # noqa: F821
schema = dbutils.widgets.get("schema")  # noqa: F821

silver = spark.table(f"{catalog}.{schema}.silver_sales")  # noqa: F821
gold = daily_revenue(silver)
gold.write.mode("overwrite").saveAsTable(f"{catalog}.{schema}.gold_daily_revenue")
gold.show()
