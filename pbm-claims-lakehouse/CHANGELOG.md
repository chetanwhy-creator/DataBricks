# Changelog

## 1.1.0 - 2026-12-28
### Added
- CR-001: prior authorizations from a REST API, and the KPI table `kpi_prior_auth_followup` ([details](docs/changes/CR-001-prior-authorization.md))
- Business settings with a change log: `ops.app_settings`, `ops.config_change_log`, notebook `91_change_setting`
- Separate monitoring job `pbm-claims-monitor` with 7 health checks
- Troubleshooting lab `92_troubleshooting_lab`
- Runbook, onboarding guide, low-code guide and Azure Databricks guide in `docs`

### Changed
- Rule R6 reads its limit from the setting `max_days_supply`. The default is still 365, so results are the same.
- Reconciliation has 10 checks instead of 9
- The setup creates a catalog only if it does not exist

## 1.0.0 - 2026-12-24
- First version: Bronze, Silver, Gold, reconciliation, dashboard
