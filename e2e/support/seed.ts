import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import path from 'node:path';

export type SeedData = {
  employees: Array<{
    fixtureId: string;
    workEmail: string;
    role: string;
  }>;
  tasks: Array<{
    id: string;
    title: string;
    completed: boolean;
    employeeFixture: string;
  }>;
  inputs: Record<string, string>;
  scenarios: Record<string, Record<string, unknown>>;
};

export const e2eRoot = path.resolve(__dirname, '..');
export const workspaceRoot = path.resolve(e2eRoot, '..');
export const seedPath = path.join(
  e2eRoot,
  'fixtures',
  'feat-001-private-employee-to-do-list.seed.json',
);
export const databaseUrl = 'sqlite:///../e2e/.tmp/playwright-feat-001.db';
export const employeePassword = 'CorrectHorseBattery-001!';

let cachedSeed: SeedData | undefined;

export function readSeed(): SeedData {
  if (!cachedSeed) {
    cachedSeed = JSON.parse(readFileSync(seedPath, 'utf8')) as SeedData;
  }

  return cachedSeed;
}

export function employeeByFixture(fixtureId: string) {
  const employee = readSeed().employees.find((record) => record.fixtureId === fixtureId);

  if (!employee) {
    throw new Error(`Unknown employee fixture: ${fixtureId}`);
  }

  return employee;
}

export function taskById(taskId: string) {
  const task = readSeed().tasks.find((record) => record.id === taskId);

  if (!task) {
    throw new Error(`Unknown task fixture: ${taskId}`);
  }

  return task;
}

export function inputValue(inputId: string) {
  const value = readSeed().inputs[inputId];

  if (typeof value !== 'string') {
    throw new Error(`Unknown input fixture: ${inputId}`);
  }

  return value;
}

export function resetDatabase() {
  const script = String.raw`
from api.auth import hash_password
from api.db import Account, Base, Task, get_engine, reset_engine_cache, session_scope

employees = SEED_DATA["employees"]
tasks = SEED_DATA["tasks"]
password = EMPLOYEE_PASSWORD

reset_engine_cache()
engine = get_engine()
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

with session_scope() as db:
    account_ids = {}
    for employee in employees:
        account = Account(
            email=employee["workEmail"].strip().casefold(),
            password_hash=hash_password(password),
            role=employee["role"],
            is_active=True,
        )
        db.add(account)
        db.flush()
        account_ids[employee["fixtureId"]] = account.id

    for seeded_task in tasks:
        db.add(Task(
            id=seeded_task["id"],
            owner_account_id=account_ids[seeded_task["employeeFixture"]],
            title=seeded_task["title"],
            completed=seeded_task["completed"],
        ))
`;

  const executable = path.join(workspaceRoot, 'backend', '.venv', 'bin', 'python');
  execFileSync(
    executable,
    [
      '-c',
      [
        'import json',
        `SEED_DATA = json.loads(${JSON.stringify(JSON.stringify(readSeed()))})`,
        `EMPLOYEE_PASSWORD = ${JSON.stringify(employeePassword)}`,
        script,
      ].join('\n'),
    ],
    {
      cwd: path.join(workspaceRoot, 'backend'),
      env: {
        ...process.env,
        DATABASE_URL: databaseUrl,
        PYTHONPATH: path.join(workspaceRoot, 'backend'),
      },
      stdio: 'pipe',
    },
  );
}

export async function openSignIn(page: import('@playwright/test').Page) {
  await page.context().clearCookies();
  await page.goto('/');
  await page.getByRole('heading', { name: 'Sign in' }).waitFor();
}

export async function signInAs(
  page: import('@playwright/test').Page,
  email: string,
  password = employeePassword,
) {
  await page.getByLabel('Work email').fill(email);
  await page.getByLabel('Password').fill(password);
  await page.getByRole('button', { name: 'Sign in' }).click();
}

export function taskCard(page: import('@playwright/test').Page, title: string) {
  return page.getByRole('listitem').filter({ has: page.getByRole('heading', { name: title }) });
}
