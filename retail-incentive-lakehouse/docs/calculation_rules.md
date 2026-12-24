# Calculation rules and data flow

## Periods
| Term | Meaning |
|---|---|
| posting period | Month in which a transaction was recorded |
| sales period | Month of the original sale. For a return, this is the month of the sale being returned |
| payout period | Month being paid |

## Retailer incentive (SLAB)
`achievement % = net sales / target x 100`. The whole net sales amount earns the rate of the slab reached.
The lower limit is included and the upper limit is not: exactly 100 % belongs to the 100 % slab.

Example, Beverages: target 10,000 and net sales 10,000 gives 100 %, rate 3 %, incentive 300.

## Distributor commission (TIERED)
Each part of the monthly sales earns its own rate. For sales of 600,000:

| Band | Amount in band | Rate | Commission |
|---|---|---|---|
| 0 - 200,000 | 200,000 | 0.5 % | 1,000 |
| 200,000 - 500,000 | 300,000 | 1.0 % | 3,000 |
| above 500,000 | 100,000 | 1.5 % | 1,500 |
| **Total** | | | **5,500** |

## Clawback
Returns posted after a month was paid reduce the net sales of that month. The month is recalculated with everything
known now, and the ledger gets one line for the difference:

`payout amount = entitlement now - total already paid`

A real case from the sample data: retailer R0035 was paid 4,233.59 for Personal Care in January. A February return
reduced its achievement to 83.43 %, below the first paying slab (85 %), so the full 4,233.59 is recovered in February.

## Which version of the rules applies
The retailer hierarchy and the schemes are SCD Type 2 tables. A month is always calculated with the version valid on the
**last day of the sales month**, even if it is recalculated later.

## Data-quality rules for sales
| Rule | A row fails when |
|---|---|
| S1_TXN_TYPE | the type is not SALE, RETURN or CANCEL |
| S2_UNKNOWN_RETAILER | the retailer is not in the hierarchy |
| S3_CATEGORY | the category is not known |
| S4_QUANTITY | the quantity is missing, zero or negative |
| S5_AMOUNT_MISMATCH | quantity x price - discount differs from the net amount by more than 0.01 |
| S6_TIMESTAMP | the date is missing or invalid |
| S7_ORIGINAL_SALE_MISSING | a return or cancellation points to a sale that does not exist |

## Changing a rule
| Change | Where |
|---|---|
| Rates, slabs, new scheme | Next month's `schemes.json`. No code change; the old version is kept |
| Retailer moves to another distributor | Next month's `retailers.csv` |
| Quality rule | `src/retail/transforms.py`, plus a test in `tests/` |
