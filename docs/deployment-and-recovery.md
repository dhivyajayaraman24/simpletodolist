# Deployment and Recovery

This application is released only into the business-owned cloud account chosen
by the business owner and technical lead under ARC-OQ-001. The React app and
FastAPI API run on the same HTTPS origin, with `/api/...` served by FastAPI and
all frontend calls kept same-origin.

## Production Configuration

- Use managed PostgreSQL over TLS in production. Production startup must not
  silently fall back to SQLite when `DATABASE_URL` is absent or invalid.
- Keep database encryption, backup encryption, and key management on
  provider-managed keys unless ARC-OQ-001 records a different approved key
  plan.
- Store `DATABASE_URL`, session settings, seed settings, and operational
  secrets in the provider secret store. Do not place secrets in frontend files,
  `VITE_*` variables, source control, or build artifacts.
- Restrict platform, database, backup, and log access to designated staff with
  least-privilege roles and staff offboarding review before launch.
- Configure application, platform, database, and backup telemetry without task
  titles, passwords, session cookies, raw tokens, or credential material.
  Correlate requests with non-sensitive request IDs and account IDs when the
  provider supports it.
- Record provider backup retention, audit-log retention, and access-log
  retention before launch. Any unset retention value is a pre-release gate.

## Operational Monitoring

Before release, verify platform availability, application latency, application
error rate, database health, and backup job status dashboards in the production
account. Alerts for application downtime and failed backups must reach the
designated staff channel and at least one accountable staff member.

## ARD-OPS-001 Release Workload

Run ARD-OPS-001 before release in the selected environment with synthetic
accounts and synthetic task titles only. Record:

- Environment, build identifier, database tier, app tier, region, and date.
- Synthetic dataset size and account count.
- Request mix for authenticated list, add, and complete operations. ARC-OQ-006
  must settle the exact mix before this gate is run.
- Ten concurrent authenticated users.
- Combined end-to-end latency and per-operation end-to-end latency.
- Pass condition: at least 95% of combined requests and at least 95% of each
  operation type complete within 500 ms.

If production services are not available, record ARD-OPS-001 as a pre-release
gate instead of substituting an unapproved provider or permanent staging system.

## ARD-OPS-002 Backup and Restore

Run ARD-OPS-002 before release using managed daily backups from the selected
provider. Restore to an isolated database, never over the live database, and
record:

- Source environment, backup identifier, restore target, and restore operator.
- Recovered data age, which must be at most 24 hours.
- Elapsed recovery time, which must be within one business day.
- Provider backup policy, backup retention, restore retention, and audit
  retention.

Before reopening a restored environment:

- Invalidate restored sessions.
- Reconcile all post-backup password resets, account offboardings, and access
  changes with audit records and designated staff.
- Verify sign-in succeeds for active synthetic accounts.
- Verify owner isolation in both directions between at least two employees.
- Verify previously completed task status remains complete.
- Verify offboarded sign-in is denied.
- Verify offboarded live tasks are absent.

If the managed backup service or audit records are not available yet, ARD-OPS-002
remains a pre-release gate.
