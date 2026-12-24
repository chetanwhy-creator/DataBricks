# PBM Pharmacy Claims Lakehouse

A Databricks Medallion lakehouse for US Pharmacy Benefit Management (PBM) claims. It loads daily NCPDP-style claim files
(B1 billing, B2 reversal), checks them, matches reversals to their claims, and publishes reconciled KPIs.

> Portfolio project. All members, pharmacies, prescribers, NDCs and amounts are synthetic.

**Stack:** Databricks, PySpark, Spark SQL, Delta Lake, Auto Loader, Unity Catalog, Databricks Jobs, AI/BI dashboard, pytest

```mermaid
flowchart LR
  F[Daily claim files<br/>CSV] -->|Auto Loader| B[(Bronze<br/>claims_raw)]
  B --> Q{9 quality rules}
  Q -->|fail| X[(claims_quarantine<br/>with every reason)]
  Q -->|pass| D[De-duplicate]
  D --> T[(claim_transactions)]
  T -->|match B2 to B1| C[(claims<br/>PAID / REJECTED / REVERSED)]
  C -->|incremental MERGE| G[(fact_claims<br/>+ 6 dimensions)]
  G --> K[(KPI tables)] --> R{Reconciliation}
  R -->|tie out| DB[Dashboard]
  R -->|any mismatch| E[Job fails, email]
```

## Run it in Databricks (Free Edition works)

1. In Databricks open **Workspace > Create > Git folder**, paste `https://github.com/chetanwhy-creator/DataBricks`, and choose **Create Git folder**.
2. Open `pbm-claims-lakehouse/databricks.yml` in that folder, click the **deployments icon**, choose target **dev**, and click **Deploy**.
3. In **Bundle resources**, click the **run (play) icon** next to `pbm-claims-daily`.
4. Run it again for the next day's file. There are 10 days. On day 5 the file of day 4 is delivered a second time.
   To load everything at once, run the job with the parameter `batch = all`.

**Without a bundle:** open the `notebooks` folder and run the numbered notebooks in order with serverless compute.

All notebooks have the parameters `catalog` (default `workspace`) and `schema_prefix` (default `pbm`).

**Dashboard:** in **Dashboards**, choose **Create dashboard > Import dashboard from file** and select `dashboards/pbm_claims.lvdash.json`.
It reads `workspace.pbm_gold`; change the dataset queries if you use other names.

## Expected result after all 10 days

| Check | Value |
|---|---|
| Raw rows received | 4,819 |
| = loaded transactions + quarantined + duplicates | 4,313 + 20 + 486 |
| Claims in `fact_claims` | 4,126 |
| Reversals received / matched / waiting for a claim | 187 / 185 / 2 |
| Gross paid / reversed / net paid | 505,597.84 / 15,659.81 / 489,938.03 |

## How the difficult parts work

**Reversal matching.** A B2 carries no reference to the original authorization number, so it is matched on pharmacy, prescription,
fill number and date of service. One fill can be billed, reversed and billed again, so the reversal cancels the latest *paid* claim
submitted before it. If the reversal arrives before its claim, it waits in `unmatched_reversals` and is matched on a later run.

**Incremental and safe to re-run.** Each step stores a high watermark, and stores it last. After a crash, the same rows are processed
again, and because all writes are MERGEs on a business key, nothing is counted twice.

**Quality rules**

| Rule | A good row has |
|---|---|
| R1_TRANSACTION_CODE | B1 or B2 |
| R2_NDC_FORMAT | an 11-digit NDC |
| R3_MEMBER_ID | M followed by 9 digits |
| R4_DATE_OF_SERVICE | a valid date, not after submission |
| R5_QUANTITY | quantity above 0 (B1 only) |
| R6_DAYS_SUPPLY | 1 to 365 days (B1 only) |
| R7_PHARMACY_NPI | a 10-digit NPI |
| R8_REJECT_CODE_INTEGRITY | a known reject code if rejected, none if paid |
| R9_AMOUNT_TIE_OUT | total = ingredient cost + dispensing fee - patient pay |

**Star schema.** `fact_claims` with `dim_date`, `dim_member`, `dim_drug`, `dim_pharmacy`, `dim_prescriber`, `dim_plan`.

**Reconciliation demo.** Run `90_demo_break_and_restore` with `action = break`, then `06_reconcile`: it fails and names the checks.
`action = restore` uses Delta time travel to undo the change.

## Structure

| Path | Content |
|---|---|
| `data/raw` | 10 daily claim folders and 6 reference files |
| `notebooks` | One notebook per job task |
| `src/pbm` | Transformations, quality rules, Delta helpers |
| `resources`, `databricks.yml` | Job definition and bundle |
| `dashboards` | Dashboard file |
| `tools/generate_data.py` | Creates the data (fixed seed) |

## Tests

```bash
cd pbm-claims-lakehouse
pip install -r requirements-dev.txt     # Python 3.10+ and Java 17 or 21
pytest tests -q                          # 18 unit tests on Apache Spark
python tests/run_local.py --runs 3 --replay --show
```

`run_local.py` reads the real job definition in `resources/` and runs every task in order on a laptop, using
[pysail](https://github.com/lakehq/sail) as a Delta-capable Spark Connect engine. `--replay` deletes the watermarks and runs
the job again, to prove that a re-run changes nothing. Auto Loader, `OPTIMIZE` and Unity Catalog volumes exist only on
Databricks, so the local runner replaces or skips them.
