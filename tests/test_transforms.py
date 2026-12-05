from sales_pipeline.transforms import clean_sales, daily_revenue, generate_sample_sales


def test_clean_sales_removes_bad_and_duplicate_rows(spark):
    silver = clean_sales(generate_sample_sales(spark))
    ids = sorted(r.order_id for r in silver.collect())
    # O-003 kept once, O-004 (null qty) and O-005 (negative qty) dropped
    assert ids == ["O-001", "O-002", "O-003", "O-006"]


def test_clean_sales_adds_total_amount(spark):
    silver = clean_sales(generate_sample_sales(spark))
    totals = {r.order_id: r.total_amount for r in silver.collect()}
    assert totals["O-002"] == 50.0
    assert totals["O-006"] == 75.0


def test_daily_revenue(spark):
    gold = daily_revenue(clean_sales(generate_sample_sales(spark)))
    result = [(str(r.order_date), r.revenue, r.orders) for r in gold.collect()]
    assert result == [
        ("2026-01-01", 1250.0, 2),
        ("2026-01-02", 300.0, 1),
        ("2026-01-03", 75.0, 1),
    ]
