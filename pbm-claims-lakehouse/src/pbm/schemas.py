"""Column list of the daily claim file. The comment is the NCPDP D.0 field each column is modelled on."""

CLAIM_COLUMNS = [
    "authorization_number",      # 503-F3
    "transaction_code",          # 103-A3  B1 = billing, B2 = reversal
    "transaction_status",        # 112-AN  P = paid, R = rejected, A = approved (reversal accepted)
    "bin_number",                # 101-A1
    "pcn",                       # 104-A4
    "group_id",                  # 301-C1
    "cardholder_id",             # 302-C2
    "service_provider_id",       # 201-B1  pharmacy NPI
    "prescriber_id",             # 411-DB  prescriber NPI
    "prescription_ref_number",   # 402-D2
    "fill_number",               # 403-D3
    "date_of_service",           # 401-D1  CCYYMMDD
    "product_service_id",        # 407-D7  NDC, 11 digits
    "quantity_dispensed",        # 442-E7
    "days_supply",               # 405-D5
    "ingredient_cost_paid",      # 506-F6
    "dispensing_fee_paid",       # 507-F7
    "patient_pay_amount",        # 505-F5
    "total_amount_paid",         # 509-F9
    "reject_code",               # 511-FB
    "submitted_at",              # not NCPDP: time the switch received the transaction
]

REFERENCE_FILES = ["plans", "drugs", "pharmacies", "prescribers", "members", "reject_codes"]
