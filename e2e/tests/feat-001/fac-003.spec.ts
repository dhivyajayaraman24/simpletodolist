import { expect, test } from '@playwright/test';
import {
  employeeByFixture,
  employeePassword,
  inputValue,
  openSignIn,
  readSeed,
  resetDatabase,
  signInAs,
  taskCard,
} from '../../support/seed';

test('New employee adds their first task', { tag: ['@FEAT-001', '@FAC-003'] }, async ({ page }) => {
  const scenario = readSeed().scenarios['FAC-003'];
  const employee = employeeByFixture(scenario.employeeFixture as string);
  const newTitle = inputValue(scenario.newTitleInput as string);

  await test.step('Given a provisioned employee has no tasks', async () => {
    resetDatabase();
    await openSignIn(page);
  });

  await test.step('When the employee signs in with their work email and valid password', async () => {
    await signInAs(page, employee.workEmail, employeePassword);
  });

  await test.step('Then the employee sees No tasks yet', async () => {
    await expect(page.getByRole('heading', { name: 'No tasks yet' })).toBeVisible();
  });

  await test.step('And the Add a task form is available', async () => {
    await expect(page.getByRole('heading', { name: 'Add a task' })).toBeVisible();
    await expect(page.getByLabel('Task title')).toBeEditable();
    await expect(page.getByRole('button', { name: 'Add task' })).toBeEnabled();
  });

  await test.step('When the employee submits a nonblank task title', async () => {
    await page.getByLabel('Task title').fill(newTitle);
    await page.getByRole('button', { name: 'Add task' }).click();
  });

  await test.step('Then the new task is shown as Open', async () => {
    const card = taskCard(page, newTitle);
    await expect(card).toBeVisible();
    await expect(card.getByText('Open', { exact: true })).toBeVisible();
  });

  await test.step('And the task counts show one open task and no completed tasks', async () => {
    await expect(page.getByText('1 open · 0 complete')).toBeVisible();
  });

  await test.step('And No tasks yet is no longer displayed', async () => {
    await expect(page.getByRole('heading', { name: 'No tasks yet' })).toHaveCount(0);
  });
});
