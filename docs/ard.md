# Architecture Requirements Document (ARD)

## Document Metadata

- **Product/Application:** Employee To-Do List
- **Version:** 1.0

---

## 1. Architecture Summary

Deploy one managed web application under the business’s cloud account. FastAPI serves the React build and task API from the same HTTPS origin. Managed PostgreSQL is the system of record for employee accounts, sessions, and tasks. FastAPI verifies credentials and enforces task ownership; React never decides which records an employee may access. The release stays within one feature and one implementation specification.

## 2. Architecture Drivers

- PRD-FR-001 — Employees sign in with a provisioned work email and password; invalid credentials produce a generic error and expose no task data.
- PRD-FR-002 — Employees add, view, and complete tasks. Titles and completion status persist across sessions.
- PRD-NFR-001 — Signed-out requests and cross-account reads and changes are denied by the server.
- CON-001 — Deliver one feature and one specification with three to five implementation tasks.
- CON-002 — No fixed deadline, budget cap, required hosting provider, or special compliance requirements were specified in the approved product requirements.

## 3. Architecture Principles

1. Derive employee identity and task ownership from the server-side session, never from client-supplied owner information.
2. Prefer one deployable application and managed infrastructure over separate services for this release.
3. Reuse established repository and platform patterns where appropriate.
4. Keep presentation, orchestration, domain, integration, and persistence concerns separated.

## 4. System Context

### 4.1 Actors

- **Employee** — Uses a browser to sign in, add and view private tasks, mark tasks complete, and sign out.
- **Designated staff member** — Provisions accounts, resets passwords, and offboards employees through operator-only tooling; receives operational alerts.
- **Business owner** — Owns the cloud account and is accountable for provider selection and access to production operations.

### 4.2 External Systems

| ID | System | Purpose | Interface | Owner |
|---|---|---|---|---|
| EXT-001 | Managed cloud application platform | Host the application, terminate HTTPS, store secrets, and provide logs, metrics, and alerts | Managed platform controls and runtime integrations; provider TBD (ARC-OQ-001) | Business owns the cloud account; provider operates the platform |
| EXT-002 | Managed PostgreSQL | Persist application records and provide managed backups and restoration | PostgreSQL protocol over TLS; provider backup and restore controls | Business owns the database service and data; provider operates the service |

No external identity provider, email delivery integration, or task-import integration is required.

## 5. Technology Stack

| Layer | Technology | Version/Constraint | Rationale |
|---|---|---|---|
| Frontend | React | Use the repository-supported React stack | Standard frontend technology stack for generated applications. |
| Backend | FastAPI | Use the repository-supported FastAPI stack | Standard backend API technology stack for generated applications. |
| Data | Managed PostgreSQL | Supported major version TBD (ARC-OQ-001) | One transactional store for accounts, sessions, and tasks, with managed recovery. |
| Hosting | Managed cloud provider other than Render | Provider TBD before deployment (ARC-OQ-001); business-owned account; one HTTPS origin | Reduces the infrastructure the small business must operate. |

## 6. Logical Architecture

### 6.1 Components

#### COMP-001 — React Web UI

- **Responsibility:** Render sign-in and the private task list, including empty, invalid-title, and completed states.
- **Inputs:** Employee actions and API responses.
- **Outputs:** Same-origin API requests and employee-visible state.
- **Dependencies:** COMP-002.
- **Repository Area:** `TBD` (ARC-OQ-002).

#### COMP-002 — FastAPI Application

- **Responsibility:** Serve the React build, verify credentials, manage sessions, validate task inputs, and authorize task reads and changes.
- **Inputs:** Browser requests, session cookies, credentials, and task inputs.
- **Outputs:** Static assets, API responses, session cookies, database operations, and sign-in audit events.
- **Dependencies:** COMP-004, EXT-001.
- **Repository Area:** `TBD` (ARC-OQ-002).

#### COMP-003 — Staff Account Tool

- **Responsibility:** Provide operator-only commands for provisioning, password resets, and offboarding without exposing an account-management screen.
- **Inputs:** Authorized staff commands and account details.
- **Outputs:** Account lifecycle changes, session revocation, offboarding task deletion, and staff-action audit events.
- **Dependencies:** COMP-004, EXT-001.
- **Repository Area:** `TBD` (ARC-OQ-002).

#### COMP-004 — Data Access and Schema

- **Responsibility:** Define database relationships and implement persistence, ownership-scoped queries, and account lifecycle transactions.
- **Inputs:** Trusted application identity and validated persistence operations.
- **Outputs:** Account, session, and task records or transaction outcomes.
- **Dependencies:** EXT-002.
- **Repository Area:** `TBD` (ARC-OQ-002).

### 6.2 Data Flow

1. The browser loads React from FastAPI and submits work-email and password credentials over HTTPS. FastAPI verifies the password against the stored hash and records the outcome. On success, it creates a PostgreSQL session, sets a secure cookie, and the UI opens the employee’s list.
2. The browser sends list, create, and complete requests with the session cookie. FastAPI resolves the active employee, validates the input, and scopes database operations to that employee. React renders only the returned tasks and statuses.
3. Sign-out revokes the current session. A staff password reset revokes all sessions for the account. Offboarding disables sign-in, revokes all sessions, and deletes the employee’s live tasks in one database transaction.
4. The platform collects sign-in outcomes and staff-action audit records. Managed database backups support restoration; the recovery runbook must account for account revocations and offboarding after the restored backup was taken.

## 7. Architecture Decisions

### ARD-DEC-001 — One Same-Origin Managed Deployment

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-NFR-001

**Decision**

Serve the React build and FastAPI API from one HTTPS origin on a managed cloud platform other than Render. Use managed PostgreSQL and keep both services in the business’s cloud account. Select the provider before deployment.

**Rationale**

One origin simplifies cookie handling, and the managed platform reduces operational work without requiring separate frontend and backend deployments.

**Consequences**

- React and FastAPI ship together. Production depends on the selected provider’s managed application and database capabilities.

**Alternatives Considered**

- Separate origins, Render, and single-instance SQLite were considered and not selected.

### ARD-DEC-002 — Application-Owned Credentials and Sessions

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-NFR-001

**Decision**

FastAPI verifies credentials. PostgreSQL stores server-side sessions referenced by a secure browser cookie. Sessions expire after a fixed one-workday limit measured from sign-in, even if the browser stays open. Sign-out revokes the current session; password reset and offboarding revoke all sessions for the account. Staff provision accounts and reset passwords using operator-only commands.

**Rationale**

Server-side sessions let the application revoke access without waiting for an issued cookie to expire. Staff can manage accounts without a public registration or reset flow.

**Consequences**

- Authenticated requests depend on PostgreSQL session state. The exact one-workday duration remains TBD (ARC-OQ-003).

**Alternatives Considered**

- Managed identity and signed-cookie sessions were considered and not selected.

### ARD-DEC-003 — Employee-Owned Data and Offboarding

- **Status:** Accepted
- **Related Requirements:** PRD-FR-002, PRD-NFR-001

**Decision**

Classify task titles and completion status as confidential business data. Scope all application task access to the signed-in employee. On offboarding, disable sign-in, revoke all sessions, and delete the live list; existing backup copies expire on the standard backup schedule. Provisioning and account operations do not grant staff a task-list view.

**Rationale**

Owner-scoped access preserves list privacy, and live deletion avoids retaining former employees’ lists in the running application.

**Consequences**

- Recovery from an older backup requires reconciling subsequent password resets and offboarding before reopening access. There is no automated task import.

**Alternatives Considered**

- Retaining offboarded lists for a defined period or until staff request deletion was considered and not selected.

### ARD-DEC-004 — Platform-Managed Operations

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-NFR-001

**Decision**

Use local development and testing plus managed production, without a separate managed staging environment. Use platform logs and metrics, daily managed backups, and alerts to designated staff for application unavailability and failed backups. Use the provider’s log retention schedule for sign-in outcomes and staff account actions, and document it before launch.

**Rationale**

Managed operations provide backup and incident visibility without adding always-on environments or a separate audit store.

**Consequences**

- Provider selection must verify backup, alerting, and audit-retention capabilities. Pre-release tests must use test accounts and data rather than employee lists.

**Alternatives Considered**

- A permanent managed staging environment, manual-only monitoring, and separate audit retention were considered and not selected.

## 8. API and Integration Architecture

The following routes and payload shapes are proposed implementation contracts (assumption). React and FastAPI release together; the API is private to the application and has no independent public version. Use consistent, non-sensitive errors. Do not automatically retry sign-in or task creation.

### ARD-API-001 — Sign-In

- **Type:** REST
- **Operation/Topic:** `POST /api/session`
- **Provider:** COMP-002
- **Consumers:** COMP-001
- **Authentication:** Work email and password for an active provisioned account.
- **Versioning:** Internal, released with the UI.

**Request/Input Contract**

JSON with `email` and `password`.

**Response/Output Contract**

On success, set the session cookie and let the UI open the private list. Never return credentials or the session token in a response body.

**Error Handling**

Invalid credentials produce a generic sign-in failure without disclosing whether the account exists or returning task data. Control repeated sign-in attempts under ARD-SEC-001.

### ARD-API-002 — Sign-Out

- **Type:** REST
- **Operation/Topic:** `DELETE /api/session`
- **Provider:** COMP-002
- **Consumers:** COMP-001
- **Authentication:** Cookie identifies the session to revoke when present; protect the request against cross-site submission.
- **Versioning:** Internal, released with the UI.

**Request/Input Contract**

No body.

**Response/Output Contract**

Revoke the current session if present and clear the cookie. Return no task data.

**Error Handling**

Already signed out is a successful no-op. Do not report successful revocation if persistence fails.

### ARD-API-003 — List Tasks

- **Type:** REST
- **Operation/Topic:** `GET /api/tasks`
- **Provider:** COMP-002
- **Consumers:** COMP-001
- **Authentication:** Active employee session cookie.
- **Versioning:** Internal, released with the UI.

**Request/Input Contract**

No body and no client-supplied owner selector.

**Response/Output Contract**

Return only the employee’s tasks, each with `id`, `title`, and `completed`. Return an empty collection when the employee has no tasks.

**Error Handling**

Deny requests without an active session and return no task data. Reads are safe to retry.

### ARD-API-004 — Add Task

- **Type:** REST
- **Operation/Topic:** `POST /api/tasks`
- **Provider:** COMP-002
- **Consumers:** COMP-001
- **Authentication:** Active employee session cookie and cross-site request protection.
- **Versioning:** Internal, released with the UI.

**Request/Input Contract**

JSON with `title` only. Validate on the server and reject blank or whitespace-only titles. The maximum title length is TBD (ARC-OQ-005).

**Response/Output Contract**

Return the newly persisted task with `id`, `title`, and `completed` set to false. Set ownership from the session.

**Error Handling**

Invalid input creates no record. Unauthenticated requests are denied. Creation is not idempotent; if the result is uncertain, refresh the list before resubmitting.

### ARD-API-005 — Complete Task

- **Type:** REST
- **Operation/Topic:** `PUT /api/tasks/{task_id}/completion`
- **Provider:** COMP-002
- **Consumers:** COMP-001
- **Authentication:** Active employee session cookie and cross-site request protection.
- **Versioning:** Internal, released with the UI.

**Request/Input Contract**

Task ID in the path; no body or owner selector. The operation only sets completion to true.

**Response/Output Contract**

Return the employee’s task as complete. Repeating the operation leaves it complete and visible.

**Error Handling**

Deny requests without an active session. Respond the same way for a nonexistent task and a task not owned by the caller; neither case changes data.

## 9. Data Architecture

### DATA-001 — Employee Account

- **Purpose:** Identify provisioned employees and store work email, a password verifier, and account status.
- **System of Record:** Managed PostgreSQL (EXT-002).
- **Classification:** Restricted for credential verifiers; treat employee identifiers as confidential (assumption).
- **Retention:** Disable on offboarding. Retention of the disabled account record is TBD (ARC-OQ-004).
- **Key Relationships:** One account can own many tasks and sessions.

### DATA-002 — Task

- **Purpose:** Store a task ID, short text title, owner, and completion status.
- **System of Record:** Managed PostgreSQL (EXT-002).
- **Classification:** Confidential.
- **Retention:** Keep in the live database while the account is active, including after completion. Delete on offboarding; backup copies expire on the normal backup schedule (ARC-OQ-001).
- **Key Relationships:** Every task belongs to exactly one employee account.

### DATA-003 — Session

- **Purpose:** Bind an opaque browser session identifier to an employee and an absolute expiry.
- **System of Record:** Managed PostgreSQL (EXT-002).
- **Classification:** Restricted authentication material (assumption).
- **Retention:** Invalidate at the fixed one-workday limit, on sign-out, or on password reset or offboarding as applicable. Cleanup timing for expired or revoked records is TBD (ARC-OQ-004).
- **Key Relationships:** Each session belongs to one employee account.

### DATA-004 — Audit Event

- **Purpose:** Record sign-in outcomes and staff provisioning, password-reset, and offboarding actions.
- **System of Record:** Hosting platform logs (EXT-001).
- **Classification:** Confidential operational data (assumption).
- **Retention:** Use the provider’s log retention schedule and document it before launch (ARC-OQ-001).
- **Key Relationships:** Staff actions identify the operator and affected account using only the identifiers needed for accountability. No task-level audit history is collected.

### Data Migration

- **Required:** No.
- **Approach:** No automated import. Employees manually add active items from notes or messages (assumption carried forward from the approved product requirements).

## 10. Security Architecture

### ARD-SEC-001 — Credential and Session Protection

- **Related Requirements:** PRD-FR-001, PRD-NFR-001

The implementation must:

- Store passwords only as salted hashes using an established password-hashing library; protect the operator’s password input from command history and logs.
- Use opaque server-side sessions with `Secure`, `HttpOnly`, and `SameSite` cookie attributes. Enforce expiry and revocation on the server, and protect state-changing requests against cross-site submission.
- Limit repeated sign-in attempts and return the same credential error for an unknown email and an incorrect password.

The implementation must not:

- Store plaintext passwords, put credential or session material in logs, or provide public signup or self-service password reset endpoints.

### ARD-SEC-002 — Owner-Scoped Task Access

- **Related Requirements:** PRD-FR-002, PRD-NFR-001

The implementation must:

- Require an active employee session for every task operation. Derive the owner from that session, set ownership on creation, and include ownership in database reads and updates.
- Keep operator commands behind designated staff access, separate from public browser routes.

The implementation must not:

- Trust browser-supplied ownership, expose another employee’s task data, or give staff an in-app view of employee task lists.

### ARD-SEC-003 — Production Data Protection and Audit

- **Related Requirements:** PRD-FR-001, PRD-NFR-001

The implementation must:

- Keep production secrets in the platform secret store, require encrypted browser and database connections, and use provider-managed encryption keys for the database and backups.
- Record sign-in outcomes and staff account actions using only the data needed to operate and investigate the service.

The implementation must not:

- Log passwords, password verifiers, session tokens, secrets, or task titles. No special compliance requirements were specified for this release.

### Security Controls

- **Authentication:** Application-verified work email and password; revocable PostgreSQL sessions with a fixed one-workday expiry (ARD-SEC-001).
- **Authorization:** Server-enforced task ownership and operator-only account commands (ARD-SEC-002).
- **Secrets Management:** Hosting platform secret store (ARD-SEC-003).
- **Encryption:** HTTPS, encrypted database connections, and provider-managed keys for the database and backups (ARD-SEC-003).
- **Audit Logging:** Sign-in outcomes and staff account actions; provider log retention documented before launch (ARD-SEC-003).
- **Dependency/CVE Scanning:** Enforced by BuildIQ's build checks
- **SBOM:** Not in scope for now

## 11. Reliability, Performance, and Scalability

### ARD-OPS-001 — Task API Latency

- **Target:** At least 95% of task API requests finish within 500 ms at 10 concurrent users in a pre-release load test.
- **Validation Method:** Exercise list, add, and complete requests concurrently with authenticated test accounts. Report end-to-end API latency for the combined workload and by operation; record the environment and request mix for reproducibility (ARC-OQ-006).

### ARD-OPS-002 — Database Recovery

- **Target:** Daily managed backups; no more than 24 hours of data loss and service restored within one business day after a database incident.
- **Validation Method:** Restore a managed backup into an isolated recovery database. Measure the age of the recovered data and elapsed recovery time, then verify sign-in, owner isolation, and stored task status. Reconcile post-backup password resets and offboarding, and invalidate restored sessions before resuming access. Verify that offboarded employees still cannot sign in and their tasks are not present in live data.

## 12. Observability

- **Logging:** Use platform logs for application errors and audit events. Audit sign-in outcomes and staff provisioning, reset, and offboarding; do not audit task creation or completion.
- **Metrics:** Use hosting-platform metrics for application availability, request latency and errors, and backup status.
- **Tracing:** No separate distributed tracing service for this single application (assumption); correlate requests using non-sensitive identifiers where platform support permits.
- **Alerting:** Route application-unavailability and failed-backup alerts to designated staff. Confirm delivery for both alert types before launch.
- **Sensitive Data Restrictions:** Exclude credentials, session material, secrets, and task titles from logs, metrics, and tracing. Do not capture request bodies containing credentials or task titles.

## 13. Deployment Architecture

- **Environments:** Local development and testing plus managed production; no permanent managed staging environment.
- **Deployment Model:** Deploy one FastAPI application that serves the React build and API under the same HTTPS origin. Connect to business-owned managed PostgreSQL over TLS.
- **Configuration Management:** Keep environment-specific configuration separate from application code. Inject production secrets through the platform secret store; restrict operator access to designated staff.
- **Rollback:** Not in scope for now
- **Infrastructure as Code:** Not in scope for now

## 14. Testing Architecture

Required test levels:

- Unit tests — Verify title validation, session expiry, and account lifecycle rules.
- Integration tests — Verify PostgreSQL persistence, session revocation, and atomic offboarding changes.
- Contract tests — Verify API inputs, responses, and error behavior, including generic sign-in failures.
- End-to-end tests — Sign in, add a task, mark it complete, sign out, and sign back in to confirm the task remains complete.
- Security tests — Verify that signed-out requests and cross-account reads and changes are denied without data leakage or mutation. Verify that expired and revoked sessions no longer authorize requests and that sensitive data is absent from audit logs.
- Performance tests, where applicable — Run ARD-OPS-001 before release and exercise the restore path in ARD-OPS-002.

Minimum quality expectations:

- **Coverage Threshold:** Enforced by BuildIQ's build checks
- **Blocking Security Severity:** Enforced by BuildIQ's build checks
- **Required Build/Lint Checks:** Enforced by BuildIQ's build checks

## 15. Architecture Constraints

- ARC-CON-001 — The implementation must follow the mandated technology stack in Section 5: React for the frontend and FastAPI for the backend.
- ARC-CON-002 — Preserve one feature and one specification with the five approved implementation tasks, per CON-001. Do not add shared lists, assignment, manager task access, task editing, deletion by employees, reopening, due dates, reminders, or self-service account management.
- ARC-CON-003 — Production uses the business’s managed cloud account, managed PostgreSQL, and one HTTPS origin; select a provider other than Render before deployment.
- ARC-CON-004 — No special compliance requirements were specified. Apply the confidentiality and security controls in Section 10.

## 16. Risks and Trade-offs

| ID | Risk/Trade-off | Impact | Mitigation |
|---|---|---|---|
| ARC-RISK-001 | An older backup predates an account change or offboarding event. | A restored database could re-enable access or reintroduce deleted live data. | Before opening the restored service, invalidate restored sessions and reconcile subsequent account changes using available audit records and staff verification. Test this in the restore drill. |
| ARC-RISK-002 | There is no permanent managed staging environment. | Platform-specific configuration issues may not appear in local tests. | Verify production configuration and exercise the deployment with designated test accounts and synthetic tasks before employee rollout. |
| ARC-RISK-003 | Backup, alerting, and log retention capabilities vary by provider. | A selected plan may not support the agreed recovery or operational requirements. | Evaluate these capabilities before selection and verify backup restoration and alert delivery before launch. |

## 17. Open Architecture Questions

Owners below are proposed role assignments (assumption).

| ID | Question | Owner | Status | Decision/Due Date |
|---|---|---|---|---|
| ARC-OQ-001 | Which managed provider and plan will be used, which PostgreSQL version does it support, and what are the backup and log retention periods? Confirm recoverability, encryption, and alert delivery. | Business owner with technical lead | Open | Provider and version before deployment; retention documented before launch |
| ARC-OQ-002 | What repository paths and operator command entry point fit the supported React and FastAPI layout? Component paths are TBD. | Technical lead | Open | Before implementation |
| ARC-OQ-003 | What exact duration represents one workday, and which sign-in throttling settings should accompany it? Both are TBD. | Business owner with technical lead | Open | Before authentication configuration |
| ARC-OQ-004 | What cleanup schedules apply to disabled employee account records and expired or revoked session records? Both are TBD; live task deletion on offboarding is settled. | Business owner with technical lead | Open | Before production provisioning |
| ARC-OQ-005 | What maximum title length and default list order should the specification use? Both are TBD; blank titles remain invalid. | Technical lead | Open | Before task API implementation |
| ARC-OQ-006 | Which pre-release environment, synthetic dataset, and request mix will be used to validate the agreed latency target without a permanent staging service? | Technical lead | Open | Before the pre-release load test |

## 18. Feature Mapping

| Feature | Relevant Components | Decision IDs | Interface IDs | Security IDs |
|---|---|---|---|---|
| FEAT-001 — Private Employee To-Do List | COMP-001, COMP-002, COMP-003, COMP-004 | ARD-DEC-001, ARD-DEC-002, ARD-DEC-003, ARD-DEC-004 | ARD-API-001, ARD-API-002, ARD-API-003, ARD-API-004, ARD-API-005 | ARD-SEC-001, ARD-SEC-002, ARD-SEC-003 |

**Single specification — five implementation tasks**

1. Build work-email and password sign-in for provisioned accounts, including generic errors, sign-out, and operator account commands (PRD-FR-001).
2. Store task titles, ownership, and completion status; enforce owner-scoped persistence and offboarding deletion (PRD-FR-002, PRD-NFR-001).
3. Build the private list and task entry form, including empty-list and invalid-title states (PRD-FR-002).
4. Add the mark-complete action and keep completed tasks visible (PRD-FR-002).
5. Verify sign-in, task creation and completion, persistence across sessions, and account isolation. Exercise the agreed latency and recovery targets (PRD-FR-001, PRD-FR-002, PRD-NFR-001, ARD-OPS-001, ARD-OPS-002).