# Databricks Portfolio

Four data engineering projects with PySpark and Delta Lake. Each folder is complete on its own: raw data, notebooks, job definition, tests and documentation.

[![tests](https://github.com/chetanwhy-creator/DataBricks/actions/workflows/ci.yml/badge.svg)](https://github.com/chetanwhy-creator/DataBricks/actions/workflows/ci.yml)

> Personal portfolio projects. All data is synthetic. No code or data of any employer or client is included.

| Project | What it shows |
|---|---|
| [PBM Claims Lakehouse](pbm-claims-lakehouse) | Medallion architecture, Auto Loader, 9 data-quality rules, claim reversal matching, star schema, reconciliation, REST API integration, monitoring, runbook |
| [Retail Incentive Lakehouse](retail-incentive-lakehouse) | SCD Type 2, slab and tiered payouts, clawbacks, Azure Data Factory definitions, Power BI guide |
| [Asset Tracking Migration](encompass-asset-tracking-migration) | Legacy PostgreSQL jobs moved to PySpark and Delta Live Tables, with 81 parity checks |
| [Hospital Lakehouse with QA Suite](ensurehealthplus-hospital-lakehouse) | MySQL extracts, metadata-driven MERGE, quarantine with retry, test cases with a defect life cycle |

## Quick start

1. In Databricks (Free Edition works) choose **Workspace > Create > Git folder** and paste `https://github.com/chetanwhy-creator/DataBricks`.
2. Open the `databricks.yml` of one project, click the **deployments icon**, choose **dev**, and click **Deploy**.
3. Run the job from **Bundle resources**. The README of the project lists the expected results.
