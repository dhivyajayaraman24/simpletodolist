# Product Requirements Document (PRD)

## Document Metadata

- **Product/Application:** Employee To-Do List
- **Version:** 1.0

---

## 1. Executive Summary

A small business needs a simple, private to-do list for each employee. Employees sign in with a work email and password, then add, view, and complete tasks in one place. This release contains one feature and one specification with five implementation tasks.

## 2. Problem Statement

Employees report missing tasks because reminders are scattered across notes and messages. The business has no baseline count of missed tasks yet.

## 3. Product Vision

Each employee has one private place to capture work tasks and see what still needs to be done.

## 4. Goals and Success Measures

### 4.1 Goals

- Give employees one place to record tasks and track completion.
- Reduce employee-reported missed tasks after rollout.

### 4.2 Success Measures

| ID | Measure | Baseline | Target | Measurement Method |
|---|---|---|---|---|
| KPI-001 | Average employee-reported missed tasks per employee | Not yet measured; collect before rollout | Lower after rollout than before | Ask the same employees the same missed-task question for comparable periods before and after rollout. |

## 5. Scope

### 5.1 In Scope

- Work-email and password sign-in for provisioned employee accounts.
- A private list where each employee can add tasks, view them, and mark them complete.

### 5.2 Out of Scope

- Shared lists, task assignment, or manager access to employee lists.
- Task editing, deletion, reopening, due dates, or reminders.
- Self-service account signup, self-service password resets, or an in-app account management screen.

## 6. Personas and Users

### PERSONA-001 — Employee

- **Description:** A small-business employee with a provisioned account and a private task list.
- **Primary Need:** Record work tasks and see which ones are still open.
- **Key Pain Point:** Tasks get missed when reminders are spread across notes and messages.

## 7. Assumptions and Dependencies

### Assumptions

- ASM-001 — A short text title is the only input needed to create a task (assumption).

### Dependencies

- DEP-001 — A designated staff member provisions accounts and handles password resets outside the app.
- DEP-002 — Employees report missed tasks before and after rollout so the business can compare results.

## 8. Functional Requirements

### PRD-FR-001 — Sign In

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-001

**Requirement**

The system shall let employees sign in with the work email and password for a provisioned account.

**Business Rationale**

Sign-in connects each employee to their own task list.

**Acceptance Criteria**

1. A provisioned employee who enters valid credentials lands on their own list.
2. An incorrect password or an unrecognized email shows a generic sign-in error, leaves the user signed out, and displays no task data.

---

### PRD-FR-002 — Add, View, and Complete Tasks

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-001

**Requirement**

The system shall let signed-in employees add tasks, view their list, and mark tasks complete. Task titles and completion status shall persist between sessions.

**Acceptance Criteria**

1. An employee with no tasks sees an empty-list message and can add their first task.
2. Submitting a nonblank title adds an incomplete task to the list. Submitting a blank or whitespace-only title shows a validation message and creates no task.
3. Marking a task complete leaves it visible with a completed status. After signing in again, the employee sees the same task and status.

## 9. Non-Functional Requirements

### PRD-NFR-001 — Private Task Access

- **Category:** Security
- **Priority:** Must

**Requirement**

The system shall enforce task ownership on the server for reads and changes.

**Acceptance Criteria**

1. A signed-out request to read or change tasks is denied and returns no task data.
2. In a test with two employee accounts, neither account can read or complete the other employee’s tasks, and denied requests leave the tasks unchanged.

## 10. User Journeys

### JOURNEY-001 — Capture and Complete a Task

1. The employee signs in with their provisioned work email and password.
2. They enter a task title and see the new task on their private list.
3. When the work is done, they mark the task complete. It stays visible as complete the next time they sign in.

**Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-NFR-001

## 11. Feature Breakdown

### FEAT-001 — Private Employee To-Do List

- **Summary:** One private list per employee with email-and-password sign-in and basic task tracking.
- **Priority:** Must
- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-NFR-001

**Single Specification — Implementation Tasks**

1. Build email-and-password sign-in for provisioned accounts, including the sign-in error state.
2. Store task titles, ownership, and completion status; enforce ownership on the server.
3. Build the private list and task entry form, including empty-list and invalid-title states.
4. Add the mark-complete action and show completion status on the list.
5. Verify sign-in, task creation and completion, persistence across sessions, and isolation between employee accounts.

## 12. Constraints

- CON-001 — Deliver one feature and one specification with three to five implementation tasks.
- CON-002 — No fixed deadline, budget cap, required technology, or special compliance requirements were specified.

## 13. Risks

| ID | Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|---|
| RISK-001 | Employees continue tracking tasks in notes or messages, limiting the benefit. | High | Medium (assumption) | At rollout, explain what belongs on the list and use the follow-up survey to learn whether tracking habits changed. |

## 14. Open Questions

| ID | Question | Owner | Status | Decision/Due Date |
|---|---|---|---|---|
| OQ-001 | Which comparable periods will be used for the pre- and post-rollout missed-task survey? | Business owner (assumption) | Open | Before baseline collection |

## 15. Release and Rollout Considerations

- **Target Release:** Initial release; no fixed date.
- **Rollout Approach:** Collect the baseline and provision accounts before giving employees access. Run a comparable follow-up survey after rollout.
- **Migration Considerations:** No automated import; employees manually add active tasks from notes or messages (assumption).
- **Training/Support Considerations:** Tell employees how to sign in, add and complete tasks, and contact the designated staff member for password resets.

## 16. Definition of Product Success

The product is successful when:

- Employees report fewer missed tasks after rollout than before.
- All Must-priority requirements are accepted.
- Verification shows that task updates persist and employees cannot access one another’s lists. No special compliance requirements were specified.