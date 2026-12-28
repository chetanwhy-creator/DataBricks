# Low-code extensions

Low-code means building with forms and ready-made blocks and writing code only where it is needed. Three ways to extend this application:

## 1. Inside Databricks (no extra licence)
| Need | Tool |
|---|---|
| Change a limit | Notebook `91_change_setting`: a form with four fields |
| Message when a number is too high | Databricks SQL alert on `gold.kpi_reject_rate_by_plan` |
| Self-service reports | AI/BI dashboard with filters |
| Questions in plain language | Genie space on the `gold` schema |

**Exercise, SQL alert:** save the query `SELECT MAX(reject_rate_pct) AS worst_rate FROM workspace.pbm_gold.kpi_reject_rate_by_plan`,
create an alert with the condition `worst_rate > 25`, and send it to your email address.

## 2. Power Automate: start the job and report the result
Needs an Azure Databricks workspace and a Power Platform licence that includes premium connectors.

1. Connections > New connection > **Azure Databricks**. Enter the host name and HTTP path of the SQL warehouse, and sign in.
2. Create a flow with the trigger **Manually trigger a flow**.
3. Add the Databricks action **Trigger a new job run** with the job ID of `pbm-claims-daily`.
4. Add **Do until** with **Get a single job run**, until the state is finished. Wait one minute in each round and set a time limit.
5. Add a **Condition** on the result. Success: Teams message. Otherwise: email with the run link.

The other direction also works: create a flow that starts with an HTTP request and enter its address as `alert_url` of the monitoring job.

## 3. Power Apps: a form for the quarantine
A canvas app connected to `silver.claims_quarantine` can show the bad rows with their reasons, so that operations can work through them without SQL.
Give the app read access only. Corrections come from the sender, not from manual edits in Silver.

## When not to use low-code
Use code for logic that needs tests, reviews and versions: matching reversals, amounts, reconciliation. Use low-code for forms, notifications and approvals.
