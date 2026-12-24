# Retail Sales Incentive & Commission Lakehouse

Calculates monthly incentives for retailers and commissions for distributors from sales, returns, targets and scheme rules, and keeps
an auditable ledger with clawbacks.

> Portfolio project. All companies, sales and amounts are synthetic.

**Stack:** Azure Data Factory, ADLS Gen2, Databricks, PySpark, Delta Lake, Unity Catalog, Databricks Jobs, Power BI, pytest

```mermaid
flowchart LR
  S[SFTP: sales] --> A[Azure Data Factory]
  H[HTTPS: schemes] --> A
  L[Blob: retailers,<br/>distributors, targets] --> A
  A --> V[(ADLS Gen2 /<br/>landing volume)] -->|Auto Loader| B[(Bronze)]
  B --> D2[(SCD2: retailers, schemes)]
  B --> SA[(Clean sales)]
  D2 --> P[Incentive engine]
  SA --> P
  P --> LE[(payout_ledger)] --> R{Reconciliation}
  R -->|tie out| RE[(payouts_released)] --> BI[Power BI]
  R -->|mismatch| N[Not released, email]
```

## Run it in Databricks (Free Edition works)

1. In Databricks open **Workspace > Create > Git folder**, paste `https://github.com/chetanwhy-creator/DataBricks`, and choose **Create Git folder**.
2. Open `retail-incentive-lakehouse/databricks.yml` in that folder, click the **deployments icon**, choose target **dev**, and click **Deploy**.
3. In **Bundle resources**, click the **run (play) icon** next to `retail-incentives-monthly`.
4. Run it again for February and March. Clawbacks appear from February on.

**Without a bundle:** open the `notebooks` folder and run the numbered notebooks in order with serverless compute.

All notebooks have the parameters `catalog` (default `workspace`) and `schema_prefix` (default `retail`).

**Azure Data Factory** needs an Azure subscription. The definitions and setup steps are in [`adf`](adf/README.md); they have been checked as
JSON but not run in a live factory. Without Azure, notebook `01_land_files` delivers the same files.

**Power BI:** see [`docs/power_bi.md`](docs/power_bi.md).

## Expected result after 3 months

| Payout month | Incentives | Commissions | Clawbacks | Net payout | % of net sales |
|---|---|---|---|---|---|
| 2025-01 | 373,375.61 | 247,872.03 | 0.00 | 621,247.64 | 3.593 |
| 2025-02 | 394,241.52 | 242,988.78 | -25,801.95 | 611,428.35 | 3.505 |
| 2025-03 | 391,721.81 | 235,929.42 | -24,744.77 | 602,906.46 | 3.520 |

## How the difficult parts work

**Slab or tiered.** A retailer's whole sales amount earns the rate of the slab reached. A distributor's sales are split into bands, and each
band earns its own rate. Examples are in [`docs/calculation_rules.md`](docs/calculation_rules.md).

**Clawback.** A return in March of a January sale changes January's result. January is calculated again, and the ledger receives the difference to
what was already paid. Old ledger lines are never changed, so every payout can be explained later.

**SCD Type 2.** Retailers change distributor, region and tier, and scheme rates change in March. Every month is calculated with the version valid on
the last day of that month. History is written with one Delta MERGE (`src/retail/scd2.py`).

**Release gate.** `payouts_released` is written only after all 9 reconciliation checks pass.

## Structure

| Path | Content |
|---|---|
| `data/raw` | Three monthly deliveries with 5 files each |
| `adf` | Data Factory pipelines, datasets, connections, trigger |
| `notebooks` | One notebook per job task |
| `src/retail/incentives.py` | Slabs, tiers, clawbacks |
| `src/retail/scd2.py` | SCD Type 2 MERGE |
| `docs` | Calculation rules, Power BI guide |

## Tests

```bash
cd retail-incentive-lakehouse
pip install -r requirements-dev.txt     # Python 3.10+ and Java 17 or 21
pytest tests -q                          # 13 unit tests on Apache Spark
python tests/run_local.py --runs 3 --replay --show
```

`run_local.py` reads the real job definition in `resources/` and runs every task in order on a laptop, using
[pysail](https://github.com/lakehq/sail) as a Delta-capable Spark Connect engine. `--replay` deletes the watermarks and runs
the job again, to prove that a re-run changes nothing. Auto Loader, `OPTIMIZE` and Unity Catalog volumes exist only on
Databricks, so the local runner replaces or skips them.
