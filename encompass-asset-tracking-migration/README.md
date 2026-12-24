# Asset Tracking: Legacy SQL to Lakehouse Migration

Migrates six legacy PostgreSQL jobs of a hospital asset-tracking platform (Bluetooth and Wi-Fi tags) to PySpark and Delta Live Tables, and proves
that old and new results are identical.

> Portfolio project. All hospitals, assets and events are synthetic. It contains no code or data of any company.

**Stack:** PostgreSQL, Databricks, PySpark, Delta Live Tables (Lakeflow Declarative Pipelines), Delta Lake, Asset Bundles, pytest

```mermaid
flowchart LR
  E[Gateway events<br/>JSON] --> PG[Legacy: 6 PostgreSQL jobs] --> LB[(Legacy results)]
  E --> DLT[Delta Live Tables pipeline<br/>Bronze, Silver, Gold] --> LH[(Lakehouse tables)]
  LB --> V{81 parity checks}
  LH --> V
  LH --> API{API response check}
  V -->|one cell differs| F[Job fails]
```

## Run it in Databricks (Free Edition works)

1. In Databricks open **Workspace > Create > Git folder**, paste `https://github.com/chetanwhy-creator/DataBricks`, and choose **Create Git folder**.
2. Open `encompass-asset-tracking-migration/databricks.yml` in that folder, click the **deployments icon**, choose target **dev**, and click **Deploy**.
3. In **Bundle resources**, click the **run (play) icon** next to `encompass-migration-validation`.

**Without a bundle:** open the `notebooks` folder and run the numbered notebooks in order with serverless compute: `00`, `01`, `02`, then the pipeline, then `03` and `04`.
The pipeline file `pipelines/asset_tracking_dlt.py` cannot be run as a notebook. It has to be started as a pipeline, which the bundle creates for you.

All notebooks have the parameters `catalog` (default `workspace`) and `schema_prefix` (default `encompass`).

## What was migrated

The analysis of the old jobs is in [`docs/dependency_map.md`](docs/dependency_map.md), generated from the SQL files.

| Legacy job | New table | Main logic |
|---|---|---|
| `stg_device_events` | `silver_device_events` | Parse JSON, drop bad rows, remove repeats |
| `trf_location_readings` | `silver_location_readings` | Strongest signal wins |
| `trf_zone_visits` | `silver_zone_visits` | Gaps and islands: readings become visits |
| `rpt_asset_status` | `gold_asset_status` | Last location, offline, low battery |
| `rpt_zone_dwell_daily` | `gold_zone_dwell_daily` | Dwell time per zone and day |
| `rpt_asset_utilization_daily` | `gold_asset_utilization_daily` | Share of time in care zones |

## How parity is proven

The legacy SQL was really executed in PostgreSQL. Its output is stored in `data/legacy_baseline`. Notebook `03` then compares:

1. **Schema:** names and types, from the PostgreSQL `information_schema`
2. **Row counts:** 576 visits, 40 assets, 42 zone-days, 119 asset-days
3. **Sums** of every numeric column
4. **Column checksums** built from key and value, so values swapped between two rows are found as well

If a checksum differs, the notebook lists the exact cells. Try it with `simulate_defect = yes`.

**Behaviour kept on purpose:** a visit that crosses midnight counts fully on its start day. This is how the legacy report worked. Improving it is a
separate change, to be agreed with the users after parity is signed off.

## More

| Topic | Where |
|---|---|
| Partitioning, Z-ordering, broadcast join, pushdown, AQE | `notebooks/90_performance_tuning.py` |
| API contract (open in Swagger) and response check | `api/openapi.yaml`, `notebooks/04_validate_api.py` |
| dev, test and prod targets | `databricks.yml` |
| Rebuild the legacy baseline | `tools/run_legacy.sh` |

## Tests

```bash
cd encompass-asset-tracking-migration
pip install -r requirements-dev.txt     # Python 3.10+ and Java 17 or 21
pytest tests -q                          # 12 unit tests on Apache Spark
python tests/run_local.py  --replay --show
```

`run_local.py` reads the real job definition in `resources/` and runs every task in order on a laptop, using
[pysail](https://github.com/lakehq/sail) as a Delta-capable Spark Connect engine. `--replay` deletes the watermarks and runs
the job again, to prove that a re-run changes nothing. Auto Loader, `OPTIMIZE`, the `dlt` module and Unity Catalog volumes exist only on
Databricks, so the local runner replaces or skips them.
