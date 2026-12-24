# Hospital Lakehouse with a Data QA Suite

Moves the MySQL data of a hospital management application (patients, doctors, appointments, laboratory, pharmacy, billing) to Databricks, and tests it
with a data-driven QA suite that opens, retests and closes defects.

> Portfolio project. All patients, doctors and bills are synthetic.

**Stack:** MySQL, Databricks, PySpark, Delta Lake, Auto Loader, Unity Catalog, Databricks Jobs, AI/BI dashboard, pytest

```mermaid
flowchart LR
  M[(MySQL<br/>8 tables)] -->|nightly extract| V[Landing volume] -->|Auto Loader| B[(Bronze)]
  B --> C{Types, rules,<br/>orphan check}
  C -->|pass: MERGE| S[(Silver)]
  C -->|fail| Q[(Quarantine)]
  Q -.->|tried again every run| C
  S --> G[(Gold<br/>no personal data)] --> T{17 test cases}
  T --> D[(Defects: open,<br/>closed, reopened)]
  T -->|critical failure| F[Job fails, email]
```

## Run it in Databricks (Free Edition works)

1. In Databricks open **Workspace > Create > Git folder**, paste `https://github.com/chetanwhy-creator/DataBricks`, and choose **Create Git folder**.
2. Open `ensurehealthplus-hospital-lakehouse/databricks.yml` in that folder, click the **deployments icon**, choose target **dev**, and click **Deploy**.
3. In **Bundle resources**, click the **run (play) icon** next to `hospital-daily-load`.
4. Run it two more times. Each run loads the next nightly extract and shows the defect life cycle below.

**Without a bundle:** open the `notebooks` folder and run the numbered notebooks in order with serverless compute.

All notebooks have the parameters `catalog` (default `workspace`) and `schema_prefix` (default `hospital`).

**Dashboard:** in **Dashboards**, choose **Create dashboard > Import dashboard from file** and select `dashboards/hospital_overview.lvdash.json`.

## What happens in the three runs

| | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| Extract | Full load | Changed rows | Changed rows |
| Test cases passed | 15 of 17 | 15 of 17 | 17 of 17 |
| DEF-BIL_02: invoice paid twice | OPEN | still OPEN | CLOSED, the source refunded it |
| DEF-BIL_03: marked PAID without payment | OPEN | still OPEN | CLOSED, the source corrected it |
| Appointments in quarantine | 12 | 4 | 4 |

In run 2, a missing patient arrives and a wrong phone number is corrected. The appointments that were waiting for those patients move to Silver by themselves.

## How the main parts work

**Metadata-driven.** `src/hospital/tables.py` describes keys, types, rules and parent tables. One notebook processes all eight tables. A new table needs one new entry.

**Quarantine with retry.** A child row without its parent is not lost and not loaded. It waits, and is checked again on every run.

**Test cases as data.** `qa/test_cases.csv` holds id, module, title, severity, type, SQL and expected value. A critical failure stops the job. A major failure opens
a defect and lets the load continue. A test that cannot run is BLOCKED and also stops the job.

**Patient privacy.** Gold has no names, phone numbers, emails or birth dates; the patient key is a one-way hash. A test case checks this on every run.
`90_patient_data_masking` adds a view that shows names only to one group. This is an example, not a certified HIPAA de-identification.

## Structure

| Path | Content |
|---|---|
| `db/mysql` | Schema, seed and daily change scripts |
| `tools/extract_from_mysql.py` | Loads MySQL and exports the extracts |
| `data/raw/extracts` | The three extracts |
| `qa/test_cases.csv` | Test cases |
| `notebooks`, `src/hospital` | Pipeline code |

## Tests

```bash
cd ensurehealthplus-hospital-lakehouse
pip install -r requirements-dev.txt     # Python 3.10+ and Java 17 or 21
pytest tests -q                          # 12 unit tests on Apache Spark
python tests/run_local.py --runs 3 --replay --show
```

`run_local.py` reads the real job definition in `resources/` and runs every task in order on a laptop, using
[pysail](https://github.com/lakehq/sail) as a Delta-capable Spark Connect engine. `--replay` deletes the watermarks and runs
the job again, to prove that a re-run changes nothing. Auto Loader, `OPTIMIZE` and Unity Catalog volumes exist only on
Databricks, so the local runner replaces or skips them.
