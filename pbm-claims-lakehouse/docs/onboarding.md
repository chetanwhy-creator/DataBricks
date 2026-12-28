# Onboarding for a new team member

## Day 1: understand
1. Read the README and follow one claim through the diagram.
2. Deploy to your own `dev` target and run the job once.
3. Answer with SQL: how many claims were rejected on 1 January, and which code was most frequent?

## Day 2: follow the data
1. Take one `authorization_number` that has the status REVERSED. Find it in `bronze.claims_raw`, `silver.claim_transactions`, `silver.claims` and `gold.fact_claims`.
2. Find one quarantined row and explain each failure reason.
3. Run `90_demo_break_and_restore` and explain why the job fails.

## Day 3: first change
1. Do all four scenarios in `92_troubleshooting_lab` before you read the fix.
2. Add a quality rule with a test: the prescriber NPI must have 10 digits.
3. Open a pull request.

## Review checklist
- Does running it twice give the same result?
- What happens with NULL, an empty file, and a duplicate?
- Can every raw row still be found in Silver, quarantine or duplicates?
- Is there a test that fails without the change?
- Are there secrets, or fixed catalog names, in the code?
- Are the CHANGELOG and the runbook up to date?

## How to ask for help
Say what you expected, what happened, what you checked, and what you think it is. Ask after 30 minutes without progress, not after a day.
