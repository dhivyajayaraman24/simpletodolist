Feature: FEAT-001 Private Employee To-Do List

  Test data: ../fixtures/feat-001-private-employee-to-do-list.seed.json

  @FEAT-001 @FAC-001
  Scenario: Provisioned employee signs in and sees their saved task list
    Given a provisioned employee has a saved open task
    When the employee signs in with their work email and valid password
    Then the employee lands on My tasks
    And the employee sees their work email
    And the employee sees their saved task list

  @FEAT-001 @FAC-002
  Scenario: Incorrect password shows the generic sign-in failure
    Given a provisioned employee exists
    When the employee attempts to sign in with an incorrect password
    Then the Sign in screen shows "Unable to sign in. Check your work email and password and try again."
    And My tasks is not displayed

  @FEAT-001 @FAC-002
  Scenario: Unknown work email shows the generic sign-in failure
    Given no employee exists for the entered work email
    When a person attempts to sign in with that work email and a password
    Then the Sign in screen shows "Unable to sign in. Check your work email and password and try again."
    And My tasks is not displayed

  @FEAT-001 @FAC-003
  Scenario: New employee adds their first task
    Given a provisioned employee has no tasks
    When the employee signs in with their work email and valid password
    Then the employee sees No tasks yet
    And the Add a task form is available
    When the employee submits a nonblank task title
    Then the new task is shown as Open
    And the task counts show one open task and no completed tasks
    And No tasks yet is no longer displayed

  @FEAT-001 @FAC-004
  Scenario: Blank task title is rejected without changing the list
    Given a signed-in employee has a saved open task
    When the employee submits a blank task title
    Then the task form shows "Enter a task title."
    And the saved task list is unchanged

  @FEAT-001 @FAC-004
  Scenario: Whitespace-only task title is rejected without changing the list
    Given a signed-in employee has a saved open task
    When the employee submits a whitespace-only task title
    Then the task form shows "Enter a task title."
    And the saved task list is unchanged

  @FEAT-001 @FAC-005
  Scenario: Completed task remains complete after signing out and back in
    Given a signed-in employee has a saved open task
    When the employee marks the task complete
    Then the task is shown as Complete
    And the completed task remains visible
    And the completed task no longer has a completion action
    And the task counts show no open tasks and one completed task
    When the employee signs out
    Then the Sign in screen is displayed
    When the employee signs back in with their work email and valid password
    Then the same task title is shown as Complete
