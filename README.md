# Databricks CI/CD Starter: Learn Git, CI/CD and Databricks Pipelines

A small, real project to practice:

- **Git**: branches, commits, pull requests, merges
- **CI** (Continuous Integration): GitHub Actions runs lint + unit tests on every pull request
- **CD** (Continuous Deployment): GitHub Actions deploys to Databricks on every merge to `main`
- **Databricks pipeline**: a 3-step job (bronze → silver → gold) deployed with **Databricks Asset Bundles**

```
 your laptop ──git push──► GitHub ──PR──► CI (lint + tests)
                                    │
                               merge to main
                                    ▼
                         CD: deploy to DEV ──run job──► approve ──► deploy to PROD
                                    │                                     │
                                    ▼                                     ▼
                          Databricks: workspace.sales_dev      workspace.sales_prod
```

## What's in the repo

| Path | What it does |
|---|---|
| `src/sales_pipeline/transforms.py` | The business logic (pure PySpark functions) |
| `tests/` | Unit tests for that logic, run locally and in CI |
| `notebooks/01_bronze.py` … `03_gold.py` | Thin Databricks notebooks that call the logic and write Delta tables |
| `databricks.yml` | Bundle config: **dev** and **prod** targets |
| `resources/sales_job.yml` | The Databricks Job (3 tasks, serverless) |
| `.github/workflows/ci.yml` | CI: runs on pull requests |
| `.github/workflows/cd.yml` | CD: runs on push to `main` |

**The pipeline**
- **Bronze**: creates a raw sales table (with deliberately bad rows: a duplicate, a missing quantity, a negative quantity)
- **Silver**: cleans it (drops bad rows, removes duplicates, adds `total_amount`)
- **Gold**: daily revenue and order count

---

## Step 0: Prerequisites

1. A **GitHub** account
2. A **Databricks** workspace. The free [Databricks Free Edition](https://www.databricks.com/learn/free-edition) works.
3. On your laptop:
   - Git
   - Python 3.11+ and Java 17 (needed to run PySpark tests locally)
   - Databricks CLI: https://docs.databricks.com/dev-tools/cli/install.html
     (macOS: `brew tap databricks/tap && brew install databricks`)

---

## Step 1: Git basics, put the project on GitHub

```bash
cd databricks-cicd-starter
git init
git add .
git commit -m "Initial commit: sales pipeline starter"
git branch -M main
```

Create an **empty** repo on GitHub (no README), then:

```bash
git remote add origin https://github.com/<your-user>/databricks-cicd-starter.git
git push -u origin main
```

> The first push will trigger the CD workflow. The deploy jobs will **fail** because you haven't added secrets yet. That's expected; you'll fix it in Step 4.

---

## Step 2: Run the tests locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

ruff check .     # lint
pytest -v        # 3 tests should pass
```

This is exactly what CI runs. **Always run it before pushing.**

---

## Step 3: Deploy to Databricks manually (understand it before automating it)

```bash
# Log in (opens a browser). Use your workspace URL, e.g. https://dbc-xxxx.cloud.databricks.com
databricks auth login --host https://<your-workspace-url>

databricks bundle validate          # checks the YAML
databricks bundle deploy -t dev     # uploads code + creates the job
databricks bundle run -t dev sales_pipeline_job   # runs it
```

In the Databricks UI, check:
- **Workflows / Jobs**: a job named `[dev <you>] sales_pipeline_job`
- **Catalog → workspace → sales_dev**: tables `bronze_sales`, `silver_sales`, `gold_daily_revenue`

Using a different catalog? Edit `variables.catalog.default` in `databricks.yml`.

---

## Step 4: Connect GitHub to Databricks (for CD)

1. **Create a token in Databricks**: Settings → Developer → Access tokens → Generate new token.
2. **Add GitHub environments**: repo → Settings → Environments → create `dev` and `prod`.
   - On `prod`, tick **Required reviewers** and add yourself. This is your manual approval gate.
3. **Add repository secrets**: Settings → Secrets and variables → Actions → New repository secret:
   - `DATABRICKS_HOST` = `https://<your-workspace-url>`
   - `DATABRICKS_TOKEN` = the token from step 1
4. **Protect `main`**: Settings → Branches → Add rule for `main`:
   - Require a pull request before merging
   - Require status checks to pass → select `lint-and-test`

Re-run the failed CD workflow from the **Actions** tab. It should go green for dev, then wait for your approval for prod.

> For real teams, use a **service principal** with OAuth instead of a personal token. Personal tokens are fine for learning.

---

## Step 5: The full CI/CD loop (the main exercise)

Now practice the workflow you'd use at work.

```bash
# 1. Always start from an up-to-date main
git checkout main
git pull

# 2. Create a feature branch
git checkout -b feature/average-order-value
```

**3. Make a change.** In `src/sales_pipeline/transforms.py`, add an average order value column to `daily_revenue`:

```python
            F.countDistinct("order_id").alias("orders"),
        )
        .withColumn("avg_order_value", F.round(F.col("revenue") / F.col("orders"), 2))
        .orderBy("order_date")
```

**4. Update the test.** In `tests/test_transforms.py`, add a test:

```python
def test_daily_revenue_avg_order_value(spark):
    gold = daily_revenue(clean_sales(generate_sample_sales(spark)))
    first_day = gold.collect()[0]
    assert first_day.avg_order_value == 625.0
```

```bash
# 5. Check locally
ruff check . && pytest -v

# 6. Commit and push the branch
git add .
git commit -m "Add average order value to gold table"
git push -u origin feature/average-order-value
```

**7. Open a pull request** on GitHub. Watch the **CI** check run on the PR.

**8. Merge** once it's green. Then go to **Actions** and watch **CD**:
- `test` → `deploy-dev` (deploys + runs the job) → `deploy-prod` waits → click **Review deployments → Approve**

**9. Verify** in Databricks that `gold_daily_revenue` now has `avg_order_value` in both `sales_dev` and `sales_prod`.

```bash
# 10. Clean up locally
git checkout main
git pull
git branch -d feature/average-order-value
```

---

## Extra exercises

1. **Break the build on purpose**: change an expected number in a test, push a branch, open a PR. See CI fail and the merge button get blocked. Fix it with another commit on the same branch.
2. **Cause a merge conflict**: edit the same line of `transforms.py` on two branches, merge one, then `git pull origin main` into the other and resolve the conflict.
3. **Add a data quality check**: a new task in `resources/sales_job.yml` that fails if `silver_sales` has any `quantity <= 0`.
4. **Schedule the job**: add to `sales_pipeline_job` in `resources/sales_job.yml`:
   ```yaml
      schedule:
        quartz_cron_expression: "0 0 6 * * ?"
        timezone_id: Asia/Singapore
   ```
   (In `dev` mode, schedules are paused automatically. In `prod` they run.)
5. **Release with tags**: change `cd.yml` so prod only deploys on tags like `v1.0.0` (`on: push: tags: ["v*"]`) and practice `git tag v1.0.0 && git push --tags`.
6. **Undo things**: try `git revert <commit>` on `main` and watch CD redeploy the old version.

---

## Git cheat sheet

| Command | Meaning |
|---|---|
| `git status` | What changed? |
| `git diff` | Show line-by-line changes |
| `git log --oneline --graph` | History |
| `git checkout -b <name>` | New branch |
| `git add . && git commit -m "msg"` | Save a snapshot |
| `git push` / `git pull` | Send to / get from GitHub |
| `git revert <sha>` | Undo a commit safely (new commit) |
| `git stash` / `git stash pop` | Park unfinished work |

## Troubleshooting

- **`pytest` fails with a Java error**: install Java 17 and set `JAVA_HOME`.
- **CD fails with an auth error**: check `DATABRICKS_HOST` has `https://` and no trailing path; regenerate the token.
- **`CATALOG_NOT_FOUND`**: your workspace has no `workspace` catalog. Change `variables.catalog.default` in `databricks.yml` to a catalog you can write to.
- **`ModuleNotFoundError: sales_pipeline` in a notebook**: the notebooks add `../src` to `sys.path`. Make sure you deployed with `databricks bundle deploy`, which uploads the `src/` folder alongside `notebooks/`.
