import { expect, test } from '@playwright/test';
import {
  employeeByFixture,
  inputValue,
  openSignIn,
  readSeed,
  resetDatabase,
  signInAs,
} from '../../support/seed';

const signInFailure = 'Unable to sign in. Check your work email and password and try again.';

test('Incorrect password shows the generic sign-in failure', { tag: ['@FEAT-001', '@FAC-002'] }, async ({ page }) => {
  const scenario = readSeed().scenarios['FAC-002'];
  const employee = employeeByFixture(scenario.knownEmployeeFixture as string);

  await test.step('Given a provisioned employee exists', async () => {
    resetDatabase();
    await openSignIn(page);
  });

  await test.step('When the employee attempts to sign in with an incorrect password', async () => {
    await signInAs(page, employee.workEmail, 'not-the-right-password');
  });

  await test.step('Then the Sign in screen shows "Unable to sign in. Check your work email and password and try again."', async () => {
    await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible();
    await expect(page.getByRole('alert')).toHaveText(signInFailure);
  });

  await test.step('And My tasks is not displayed', async () => {
    await expect(page.getByRole('heading', { name: 'My tasks' })).toHaveCount(0);
    await expect(page.getByRole('listitem')).toHaveCount(0);
  });
});

test('Unknown work email shows the generic sign-in failure', { tag: ['@FEAT-001', '@FAC-002'] }, async ({ page }) => {
  const scenario = readSeed().scenarios['FAC-002'];
  const unknownWorkEmail = inputValue(scenario.unknownWorkEmailInput as string);

  await test.step('Given no employee exists for the entered work email', async () => {
    resetDatabase();
    await openSignIn(page);
  });

  await test.step('When a person attempts to sign in with that work email and a password', async () => {
    await signInAs(page, unknownWorkEmail, 'any-password');
  });

  await test.step('Then the Sign in screen shows "Unable to sign in. Check your work email and password and try again."', async () => {
    await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible();
    await expect(page.getByRole('alert')).toHaveText(signInFailure);
  });

  await test.step('And My tasks is not displayed', async () => {
    await expect(page.getByRole('heading', { name: 'My tasks' })).toHaveCount(0);
    await expect(page.getByRole('listitem')).toHaveCount(0);
  });
});
