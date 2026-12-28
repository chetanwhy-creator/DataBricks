# Running on Azure Databricks

The code is the same as on Free Edition. What differs is everything around it. This guide has not been tested in a live Azure subscription.

> **Cost:** Azure charges for compute, storage and some networking, also in small tests. Set a budget alert first, let clusters stop after 10 to 15 minutes, and
> delete the resource group when you are finished.

| Topic | Free Edition | Azure Databricks |
|---|---|---|
| Compute | Serverless only | Serverless, or clusters that you size yourself |
| Storage | Managed by Databricks | Your ADLS Gen2 account |
| Access to storage | Automatic | Access Connector (managed identity) > storage credential > external location |
| Secrets | Databricks secret scope | Secret scope backed by Azure Key Vault |
| Sign-in | Databricks account | Microsoft Entra ID |
| Orchestration | Databricks Jobs | Jobs, or Azure Data Factory that starts a job |

## Steps
1. **Resource group** in one region, for example `rg-pbm-dev`, with a budget alert.
2. **Azure Databricks workspace**, Premium tier (needed for Unity Catalog).
3. **Storage account** with *hierarchical namespace* on, and a container `landing`.
4. **Access Connector for Azure Databricks**. Give its managed identity the role *Storage Blob Data Contributor* on the storage account.
5. In Databricks, **Catalog > External data**: create a storage credential with the connector, then an external location for
   `abfss://landing@<account>.dfs.core.windows.net/`.
6. Create the landing volume on that location **before** the first run:
   ```sql
   CREATE SCHEMA IF NOT EXISTS <catalog>.pbm_bronze;
   CREATE EXTERNAL VOLUME <catalog>.pbm_bronze.landing LOCATION 'abfss://landing@<account>.dfs.core.windows.net/pbm';
   ```
7. **Key Vault** with the secret `pa_api_token`, and a secret scope `pbm` that is backed by it.
8. Deploy this bundle. Set the `catalog` parameter to the catalog of your workspace; its name is often not `workspace`.

## Cluster questions you should be able to answer
| Question | Short answer |
|---|---|
| Job cluster or all-purpose cluster? | Job cluster for scheduled work: it starts for the run, ends after it, and costs less per hour |
| Why autoscaling? | Workers are added only while there is work |
| What is Photon? | A faster engine for SQL and DataFrame work. It has a higher price, so compare total cost, not only time |
| What is a cluster policy? | Rules set by an administrator, for example maximum size and automatic stop |
| Managed or external table? | Managed: Databricks controls the files and deletes them with the table. External: the files stay when the table is dropped |
