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

test('Provisioned employee signs in and sees their saved task list', { tag: ['@FEAT-001', '@FAC-001'] }, async ({ page }) => {
  const scenario = readSeed().scenarios['FAC-001'];
  const employee = employeeByFixture(scenario.employeeFixture as string);
  const savedTask = taskById((scenario.taskIds as string[])[0]);

  await test.step('Given a provisioned employee has a saved open task', async () => {
    resetDatabase();
    await openSignIn(page);
  });

  await test.step('When the employee signs in with their work email and valid password', async () => {
    await signInAs(page, employee.workEmail, employeePassword);
  });

  await test.step('Then the employee lands on My tasks', async () => {
    await expect(page.getByRole('heading', { name: 'My tasks' })).toBeVisible();
  });

  await test.step('And the employee sees their work email', async () => {
    await expect(page.getByText(`Signed in as ${employee.workEmail}`)).toBeVisible();
  });

  await test.step('And the employee sees their saved task list', async () => {
    const card = taskCard(page, savedTask.title);
    await expect(card).toBeVisible();
    await expect(card.getByText('Open', { exact: true })).toBeVisible();
    await expect(page.getByText('1 open · 0 complete')).toBeVisible();
  });
});
