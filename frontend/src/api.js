const signInFailure = 'Invalid email or password.';

async function readError(response, fallback) {
  try {
    const body = await response.json();
    return body.detail || fallback;
  } catch {
    return fallback;
  }
}

export async function signIn(email, password) {
  const response = await fetch('/api/session', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: JSON.stringify({ email, password }),
  });

  if (!response.ok) {
    throw new Error(await readError(response, signInFailure));
  }
}

export async function signOut() {
  const response = await fetch('/api/session', {
    method: 'DELETE',
    credentials: 'same-origin',
  });

  if (!response.ok) {
    throw new Error(await readError(response, 'Could not sign out.'));
  }
}

export async function getTasks() {
  const response = await fetch('/api/tasks', {
    credentials: 'same-origin',
    cache: 'no-store',
  });

  if (response.status === 401) {
    return { authenticated: false, tasks: [], email: '' };
  }

  if (!response.ok) {
    throw new Error(await readError(response, 'Could not load tasks.'));
  }

  return {
    authenticated: true,
    tasks: await response.json(),
    email: response.headers.get('X-Employee-Email') || '',
  };
}

export async function createTask(title) {
  const response = await fetch('/api/tasks', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: JSON.stringify({ title }),
  });

  if (!response.ok) {
    throw new Error(await readError(response, 'Could not add that task.'));
  }

  return response.json();
}

export async function getPreviewLoginCredentials() {
  const response = await fetch('/api/preview/login-credentials', {
    credentials: 'same-origin',
    cache: 'no-store',
  });

  if (response.status === 404) {
    return null;
  }

  if (!response.ok) {
    throw new Error('Could not load preview credentials.');
  }

  return response.json();
}
