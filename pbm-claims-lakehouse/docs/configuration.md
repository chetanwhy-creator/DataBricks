# Configuration register

Every place where behaviour can be changed without editing the transformation code.

| What | Where | Who changes it | How the change is recorded |
|---|---|---|---|
| Business settings and alert limits | `ops.app_settings` | Business user, with notebook `91_change_setting` | `ops.config_change_log`: ticket, reason, old and new value, user, time |
| Job parameters: `batch`, `pa_api_url` | `resources/pbm_claims.job.yml` | Developer | Git commit and CHANGELOG |
| Schedule, retries, notifications | `resources/*.job.yml` | Developer | Git commit and CHANGELOG |
| Catalog and schema prefix per environment | `databricks.yml` | Developer | Git commit |
| API token | Secret scope, key `pa_api_token` | Administrator | Never in Git |

## Changing a setting
1. Run `91_change_setting` with `setting_name`, `new_value`, `ticket` and `reason`. Without a ticket and a reason the change is refused.
2. The next job run uses the new value.
3. Check the quarantine count after that run.
4. Undo: set the old value again. It is in the log.

**A new value applies to new rows only.** Rows already in quarantine stay there. If a rule was relaxed and old rows should be loaded, a developer has to
remove those rows from the quarantine and reprocess them. Otherwise the completeness check fails, as it should.
