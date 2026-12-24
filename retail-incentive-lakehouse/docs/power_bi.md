# Power BI report

Needs Power BI Desktop (Windows, free).

## Connect
1. In Databricks open **SQL Warehouses**, choose the warehouse, then **Connection details**. Copy *Server hostname* and *HTTP path*.
2. In Power BI Desktop: **Get data > Databricks** (on Azure: *Azure Databricks*). Paste both values, choose **Import**, and sign in.
3. Select these tables from `workspace > retail_gold`: `fact_monthly_sales`, `payouts_released`, `dim_retailer`, `dim_distributor`,
   `dim_scheme`, and the four `kpi_` tables.

## Relationships
| From | To | Type |
|---|---|---|
| `fact_monthly_sales[retailer_id]` | `dim_retailer[retailer_id]` | many to one |
| `fact_monthly_sales[distributor_id]` | `dim_distributor[distributor_id]` | many to one |
| `payouts_released[scheme_id]` | `dim_scheme[scheme_id]` | many to one |

## Measures (DAX)
```dax
Net Sales = SUM ( fact_monthly_sales[net_sales] )
Net Payout = SUM ( payouts_released[payout_amount] )
Clawbacks = CALCULATE ( [Net Payout], payouts_released[line_type] = "CLAWBACK" )
Target Achievement % = DIVIDE ( SUM ( kpi_target_achievement[net_sales] ), SUM ( kpi_target_achievement[target_amount] ) )
Return Rate % = DIVIDE ( SUM ( fact_monthly_sales[returned_amount] ), SUM ( fact_monthly_sales[gross_sales] ) )
```

## Suggested pages
| Page | Visuals |
|---|---|
| Overview | Cards: Net Sales, Net Payout, Clawbacks. Line chart: `kpi_payout_cost[payout_pct_of_sales]` by month |
| Targets | Matrix: region x category with Target Achievement %. Bar chart: `kpi_top_regions` |
| Schemes | Clustered columns: `kpi_scheme_effectiveness[retailers_on_target_pct]` by scheme and month |
| Payout audit | Table from `payouts_released` with sales, achievement, rate, entitled, previously paid, payout |
