# CR-001: Follow up claims rejected for missing prior authorization

Sample change request. It shows how an enhancement goes from a question to a release.

| | |
|---|---|
| Requested by | Pharmacy operations (sample role) |
| Status | Released in 1.1.0 |
| Affected | Load job, one new Bronze, Silver and Gold table |

## 1. The need
"Many specialty claims are rejected with code 75 (Prior Authorization Required). We do not know if anybody asked for the authorization,
or if the member got the drug after it was approved."

## 2. Questions asked before building
| Question | Answer used |
|---|---|
| Where is the authorization data? | In another application, available through a REST API |
| How are a claim and an authorization connected? | By member and NDC. There is no common number |
| What if a member has several authorizations for a drug? | The one requested last counts |
| How fresh must it be? | Once a day, with the claims load |
| What does "got the drug" mean? | A paid claim for the same member and NDC after the reject |

## 3. Acceptance criteria
1. Every claim rejected with 75 is in exactly one group: APPROVED, DENIED, PENDING or NOT_REQUESTED.
2. A decision made later changes the group on the next run.
3. A short outage of the API does not fail the load. A wrong token does, with a clear message.
4. Running the job twice does not change the result.

## 4. Design
`02b_api_prior_auth` reads changed records page by page > `bronze.prior_auth_raw` (as received) > MERGE into
`silver.prior_authorizations` > `gold.kpi_prior_auth_followup`.

- **Changed records are read "at or after" the last timestamp.** The last record can come twice, which the MERGE absorbs. Reading only "after"
  could miss a record changed in the same second.
- **Rejected alternative:** a full load every day. Simpler, but slower with every month of data.

## 5. Evidence
| Criterion | Evidence |
|---|---|
| 1 | Reconciliation check "prior-auth follow-up covers every code 75 reject" |
| 2 | 10 daily runs: requests appear as PENDING and are decided on later days |
| 3 | `test_all_pages_are_read_and_temporary_errors_are_retried`, `test_wrong_token_fails_at_once` |
| 4 | `run_local.py --replay` |

Result after 10 days: 41 rejects = 17 approved, 5 denied, 9 pending, 10 not requested. None of the 17 approved cases has a later paid
claim yet. These are the members to contact first.

## 6. Release and rollback
Release: deploy the bundle, run the job once, check the reconciliation.
Rollback: deploy the previous Git version. The new tables are not read by older code and can stay.
