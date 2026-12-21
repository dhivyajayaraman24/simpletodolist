import { expect, test } from '@playwright/test';
import {
  employeeByFixture,
  employeePassword,
  openSignIn,
  readSeed,
  resetDatabase,
  signInAs,
  taskById,
  taskCard,
} from '../../support/seed';

test('Completed task remains complete after signing out and back in', { tag: ['@FEAT-001', '@FAC-005'] }, async ({ page }) => {
  const scenario = readSeed().scenarios['FAC-005'];
  const savedTask = taskById(scenario.completionTaskId as string);
  const employee = employeeByFixture(savedTask.employeeFixture);

  await test.step('Given a signed-in employee has a saved open task', async () => {
    resetDatabase();
    await openSignIn(page);
    await signInAs(page, employee.workEmail, employeePassword);
    const card = taskCard(page, savedTask.title);
    await expect(card).toBeVisible();
    await expect(card.getByText('Open', { exact: true })).toBeVisible();
  });

  await test.step('When the employee marks the task complete', async () => {
    await taskCard(page, savedTask.title)
      .getByRole('button', { name: `Mark complete: ${savedTask.title}` })
      .click();
  });

  await test.step('Then the task is shown as Complete', async () => {
    await expect(taskCard(page, savedTask.title).getByText('Complete', { exact: true })).toBeVisible();
  });

  await test.step('And the completed task remains visible', async () => {
    await expect(taskCard(page, savedTask.title)).toBeVisible();
  });

  await test.step('And the completed task no longer has a completion action', async () => {
    await expect(
      taskCard(page, savedTask.title).getByRole('button', { name: `Mark complete: ${savedTask.title}` }),
    ).toHaveCount(0);
  });

  await test.step('And the task counts show no open tasks and one completed task', async () => {
    await expect(page.getByText('0 open · 1 complete')).toBeVisible();
  });

  await test.step('When the employee signs out', async () => {
    await page.getByRole('button', { name: 'Sign out' }).click();
  });

  await test.step('Then the Sign in screen is displayed', async () => {
    await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible();
  });

  await test.step('When the employee signs back in with their work email and valid password', async () => {
    await signInAs(page, employee.workEmail, employeePassword);
  });

  await test.step('Then the same task title is shown as Complete', async () => {
    const card = taskCard(page, savedTask.title);
    await expect(card).toBeVisible();
    await expect(card.getByText('Complete', { exact: true })).toBeVisible();
  });
});
