<!-- sha256:fde5b67b9930a9601424aaf9e489670b297e05e783b4476cfb3bdf83b73607a8 -->

## Navigation
- menu: Switch to dark theme

## Screen: Sign in (`sign-in`)
- heading: Sign in
- field: Work email (email, required)
- field: Password (password, required)
- action: Sign in

## Screen: My tasks (`my-tasks`)
- heading: My tasks
- heading: Add a task
- heading: Task list
- heading: Confirm the supply order
- heading: Prepare notes for the team check-in
- heading: Send the updated coverage schedule
- field: Task title (text, required)
- action: Add task
- action: Mark complete
- statuses: Open, Complete

## Formats
- date: "2026-01-04" -> Jan 4, 2026
- date: "2027-01-04" -> Jan 4, 2027
- dateTime: 1799055000000 -> Jan 4, 2027, 9:30 AM UTC
- period: [2027, 1] -> Q1 2027

## Prototype only, never build
- demo-accounts: Shows fictional sign-in credentials and which sample list each account starts with
- demo-authentication: Simulates successful or failed sign-in using fictional accounts; no credentials are sent
- browser-storage: Uses browser storage when available to retain separate demo task lists between sessions
- sign-out-shortcut: Ends the demo session so reviewers can test signing in again
