"""Columns expected in each source file."""

SOURCES = {
    "sales_transactions": ("csv", ["txn_id", "txn_type", "original_txn_id", "retailer_id", "product_category", "sku", "quantity",
                                   "unit_price", "discount_amount", "net_amount", "txn_timestamp"]),
    "retailers": ("csv", ["retailer_id", "retailer_name", "distributor_id", "region", "city", "tier"]),
    "distributors": ("csv", ["distributor_id", "distributor_name", "region"]),
    "targets": ("csv", ["period", "retailer_id", "product_category", "target_amount"]),
    "schemes": ("json", ["scheme_id", "scheme_name", "payee_type", "product_category", "calc_method", "slabs"]),
}

SLABS_TYPE = "array<struct<from_value: double, to_value: double, rate_pct: double>>"
MONEY = "decimal(18,2)"
