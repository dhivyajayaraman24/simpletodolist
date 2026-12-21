import { expect, test } from '@playwright/test';
import {
  employeeByFixture,
  employeePassword,
  inputValue,
  openSignIn,
  readSeed,
  resetDatabase,
  signInAs,
  taskById,
  taskCard,
} from '../../support/seed';

test('Blank task title is rejected without changing the list', { tag: ['@FEAT-001', '@FAC-004'] }, async ({ page }) => {
  const scenario = readSeed().scenarios['FAC-004'];
  const employee = employeeByFixture(scenario.employeeFixture as string);
  const savedTask = taskById((scenario.initialTaskIds as string[])[0]);
  const blankTitle = inputValue((scenario.invalidTitleInputs as string[])[0]);

  await test.step('Given a signed-in employee has a saved open task', async () => {
    resetDatabase();
    await openSignIn(page);
    await signInAs(page, employee.workEmail, employeePassword);
    await expect(page.getByRole('heading', { name: 'My tasks' })).toBeVisible();
  });

  await test.step('When the employee submits a blank task title', async () => {
    await page.getByLabel('Task title').fill(blankTitle);
    await page.getByRole('button', { name: 'Add task' }).click();
  });

  await test.step('Then the task form shows "Enter a task title."', async () => {
    await expect(page.getByRole('alert')).toHaveText('Enter a task title.');
    await expect(page.getByLabel('Task title')).toBeFocused();
  });

  await test.step('And the saved task list is unchanged', async () => {
    await expect(page.getByRole('listitem')).toHaveCount(1);
    const card = taskCard(page, savedTask.title);
    await expect(card).toBeVisible();
    await expect(card.getByText('Open', { exact: true })).toBeVisible();
    await expect(page.getByText('1 open · 0 complete')).toBeVisible();
  });
});

test('Whitespace-only task title is rejected without changing the list', { tag: ['@FEAT-001', '@FAC-004'] }, async ({ page }) => {
  const scenario = readSeed().scenarios['FAC-004'];
  const employee = employeeByFixture(scenario.employeeFixture as string);
  const savedTask = taskById((scenario.initialTaskIds as string[])[0]);
  const whitespaceTitle = inputValue((scenario.invalidTitleInputs as string[])[1]);

  await test.step('Given a signed-in employee has a saved open task', async () => {
    resetDatabase();
    await openSignIn(page);
    await signInAs(page, employee.workEmail, employeePassword);
    await expect(page.getByRole('heading', { name: 'My tasks' })).toBeVisible();
  });

  await test.step('When the employee submits a whitespace-only task title', async () => {
    await page.getByLabel('Task title').fill(whitespaceTitle);
    await page.getByRole('button', { name: 'Add task' }).click();
  });

  await test.step('Then the task form shows "Enter a task title."', async () => {
    await expect(page.getByRole('alert')).toHaveText('Enter a task title.');
    await expect(page.getByLabel('Task title')).toBeFocused();
  });

  await test.step('And the saved task list is unchanged', async () => {
    await expect(page.getByRole('listitem')).toHaveCount(1);
    const card = taskCard(page, savedTask.title);
    await expect(card).toBeVisible();
    await expect(card.getByText('Open', { exact: true })).toBeVisible();
    await expect(page.getByText('1 open · 0 complete')).toBeVisible();
  });
});
