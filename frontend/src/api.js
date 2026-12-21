export const SIGN_IN_FAILURE =
  'Unable to sign in. Check your work email and password and try again.';

export class ApiRequestError extends Error {
  constructor(message, options = {}) {
    super(message);
    this.name = 'ApiRequestError';
    this.status = options.status || 0;
    this.authDenied = Boolean(options.authDenied);
    this.uncertain = Boolean(options.uncertain);
  }
}

function sanitizeDetail(detail, fallback) {
  if (typeof detail === 'string' && detail.trim() !== '') {
    return detail.replace(/^Value error,\s*/u, '');
  }

  if (Array.isArray(detail)) {
    const firstMessage = detail.find((item) => typeof item?.msg === 'string');
    if (firstMessage) {
      return firstMessage.msg.replace(/^Value error,\s*/u, '');
    }
  }

  return fallback;
}

async function readError(response, fallback) {
  try {
    const body = await response.json();
    return sanitizeDetail(body.detail, fallback);
  } catch {
    return fallback;
  }
}

export async function signIn(email, password) {
  let response;

  try {
    response = await fetch('/api/session', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ email, password }),
    });
  } catch {
    throw new ApiRequestError('Unable to sign in right now. Try again.');
  }

  if (!response.ok) {
    if (response.status === 401) {
      throw new ApiRequestError(SIGN_IN_FAILURE, { status: response.status });
    }

    throw new ApiRequestError('Unable to sign in right now. Try again.', {
      status: response.status,
    });
  }
}

export async function signOut() {
  let response;

  try {
    response = await fetch('/api/session', {
      method: 'DELETE',
      credentials: 'same-origin',
    });
  } catch {
    throw new ApiRequestError('Unable to sign out right now. Try again.');
  }

  if (!response.ok) {
    throw new ApiRequestError('Unable to sign out right now. Try again.', {
      status: response.status,
    });
  }
}

export async function getTasks() {
  let response;

  try {
    response = await fetch('/api/tasks', {
      credentials: 'same-origin',
      cache: 'no-store',
    });
  } catch {
    throw new ApiRequestError('Tasks could not be loaded. Try again.');
  }

  if (response.status === 401) {
    return { authenticated: false, tasks: [], email: '' };
  }

  if (!response.ok) {
    throw new ApiRequestError(await readError(response, 'Tasks could not be loaded. Try again.'), {
      status: response.status,
    });
  }

  return {
    authenticated: true,
    tasks: await response.json(),
    email: response.headers.get('X-Employee-Email') || '',
  };
}

export async function createTask(title) {
  let response;

  try {
    response = await fetch('/api/tasks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ title }),
    });
  } catch {
    throw new ApiRequestError(
      'We could not confirm whether the task was added. Refresh the list before adding it again.',
      { uncertain: true },
    );
  }

  if (response.status === 401) {
    throw new ApiRequestError('Authentication required.', {
      status: response.status,
      authDenied: true,
    });
  }

  if (!response.ok) {
    throw new ApiRequestError(await readError(response, 'Could not add that task.'), {
      status: response.status,
    });
  }

  return response.json();
}

export async function completeTask(taskId) {
  let response;

  try {
    response = await fetch(`/api/tasks/${encodeURIComponent(taskId)}/completion`, {
      method: 'PUT',
      credentials: 'same-origin',
    });
  } catch {
    throw new ApiRequestError(
      'We could not confirm whether the task changed. Refresh the list before trying again.',
      { uncertain: true },
    );
  }

  if (response.status === 401) {
    throw new ApiRequestError('Authentication required.', {
      status: response.status,
      authDenied: true,
    });
  }

  if (!response.ok) {
    throw new ApiRequestError(await readError(response, 'Could not mark that task complete.'), {
      status: response.status,
    });
  }

  return response.json();
}

export async function getPreviewLoginCredentials() {
  let response;

  try {
    response = await fetch('/api/preview/login-credentials', {
      credentials: 'same-origin',
      cache: 'no-store',
    });
  } catch {
    return null;
  }

  if (response.status === 404) {
    return null;
  }

  if (!response.ok) {
    return null;
  }

  return response.json();
}
