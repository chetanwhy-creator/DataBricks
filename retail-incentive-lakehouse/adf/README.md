# Azure Data Factory

These files use the folder layout of an ADF Git repository. **They need an Azure subscription**, and have been
checked as JSON only: they have not been run in a live Data Factory. Without Azure, notebook
`01_land_files` puts the same files in the same place, so the rest of the project is not affected.

```mermaid
flowchart LR
  A[SFTP<br/>sales_transactions.csv] --> L[(ADLS Gen2<br/>landing/2025-01/)]
  B[HTTPS<br/>schemes.json] --> L
  C[Blob Storage<br/>retailers, distributors, targets] --> L
  L --> J[Databricks Job] --> P[Payouts and KPIs]
  J -. on failure .-> M[Logic App email]
```

| Item | Purpose |
|---|---|
| `pl_ingest_sources` | Copies the files as they are. Each copy retries 3 times, 2 minutes apart. |
| `pl_monthly_incentives` | Runs the ingest, then the Databricks Job, and calls the alert URL if either fails. |
| `tr_monthly` | Runs on the 2nd of each month for the previous month. Created in the Stopped state. |
| `ls_*` | Connections. The SFTP password comes from Key Vault; Blob, ADLS and Databricks use the factory's managed identity. |

## Setup
1. Create a Data Factory, a Key Vault, and a storage account with hierarchical namespace (ADLS Gen2) and a container named `landing`.
2. Replace every `<placeholder>` in `linkedService`, `pipeline` and `trigger`.
3. Give the factory's managed identity: *Storage Blob Data Contributor* on the lake, *Storage Blob Data Reader* on the source account,
   *Key Vault Secrets User* on the vault, and permission to run the job in Databricks.
4. In ADF Studio choose **Manage > Git configuration**, connect the repository, and set the root folder to `/retail-incentive-lakehouse/adf`.
5. In Databricks, point the landing volume at the lake **before** running `00_setup`:
   ```sql
   CREATE EXTERNAL VOLUME workspace.retail_bronze.landing
   LOCATION 'abfss://landing@<lake-account>.dfs.core.windows.net/';
   ```
   This needs a Unity Catalog storage credential and external location for that account.
6. Run `pl_monthly_incentives` with `period = 2025-01`, then start the trigger.
