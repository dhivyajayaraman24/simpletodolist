import { CheckSquare, LogOut, Moon, Sun } from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';
import { getTasks, signOut } from './api.js';
import SignIn from './SignIn.jsx';
import Tasks from './Tasks.jsx';

const signedOutSession = {
  status: 'signedOut',
  email: '',
  tasks: [],
  error: '',
};

const loadingSession = {
  status: 'loading',
  email: '',
  tasks: [],
  error: '',
};

function signedInSession(email, tasks, generation) {
  return {
    status: 'signedIn',
    email,
    tasks,
    generation,
    error: '',
  };
}

export default function App() {
  const [theme, setTheme] = useState('light');
  const [session, setSession] = useState(loadingSession);
  const [shellMessage, setShellMessage] = useState('');
  const [signingOut, setSigningOut] = useState(false);
  const headingRef = useRef(null);
  const requestIdRef = useRef(0);
  const activeGenerationRef = useRef(0);

  const isSignedIn = session.status === 'signedIn';
  const currentPage = isSignedIn ? 'My tasks' : 'Sign in';

  const nextRequestId = useCallback(() => {
    const requestId = requestIdRef.current + 1;
    requestIdRef.current = requestId;
    return requestId;
  }, []);

  const loadTasks = useCallback(async (options = {}) => {
    const requestId = nextRequestId();
    setShellMessage('');

    if (options.showLoading) {
      setSession(loadingSession);
    }

    try {
      const result = await getTasks();
      if (requestId !== requestIdRef.current) {
        return false;
      }

      if (!result.authenticated) {
        setSession(signedOutSession);
        return false;
      }

      activeGenerationRef.current = requestId;
      setSession(signedInSession(result.email, result.tasks, requestId));
      return true;
    } catch (error) {
      if (requestId !== requestIdRef.current) {
        return false;
      }

      setSession({
        status: 'loadError',
        email: '',
        tasks: [],
        error: error.message || 'Tasks could not be loaded. Try again.',
      });
      return false;
    }
  }, [nextRequestId]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    const requestId = nextRequestId();
    let cancelled = false;

    getTasks()
      .then((result) => {
        if (cancelled || requestId !== requestIdRef.current) {
          return;
        }

        if (!result.authenticated) {
          activeGenerationRef.current = 0;
          setSession(signedOutSession);
          return;
        }

        activeGenerationRef.current = requestId;
        setSession(signedInSession(result.email, result.tasks, requestId));
      })
      .catch((error) => {
        if (cancelled || requestId !== requestIdRef.current) {
          return;
        }

        setSession({
          status: 'loadError',
          email: '',
          tasks: [],
          error: error.message || 'Tasks could not be loaded. Try again.',
        });
      });

    return () => {
      cancelled = true;
      if (requestId === requestIdRef.current) {
        requestIdRef.current += 1;
      }
    };
  }, [nextRequestId]);

  useEffect(() => {
    if (session.status === 'loading') {
      return undefined;
    }

    const frame = window.requestAnimationFrame(() => {
      headingRef.current?.focus();
    });

    return () => window.cancelAnimationFrame(frame);
  }, [session.status]);

  function handleAuthDenied() {
    requestIdRef.current += 1;
    activeGenerationRef.current = 0;
    setShellMessage('');
    setSession(signedOutSession);
  }

  function handleTaskAdded(task, sessionGeneration) {
    if (
      sessionGeneration !== requestIdRef.current
      || sessionGeneration !== activeGenerationRef.current
    ) {
      return false;
    }

    setSession((current) => {
      if (current.status !== 'signedIn' || current.generation !== sessionGeneration) {
        return current;
      }

      return signedInSession(current.email, [task, ...current.tasks], current.generation);
    });

    return true;
  }

  function handleTaskCompleted(task, sessionGeneration) {
    if (
      sessionGeneration !== requestIdRef.current
      || sessionGeneration !== activeGenerationRef.current
    ) {
      return false;
    }

    setSession((current) => {
      if (current.status !== 'signedIn' || current.generation !== sessionGeneration) {
        return current;
      }

      return signedInSession(
        current.email,
        current.tasks.map((existing) => (existing.id === task.id ? task : existing)),
        current.generation,
      );
    });

    return true;
  }

  async function handleSignedIn() {
    await loadTasks({ showLoading: true });
  }

  async function handleSignOut() {
    setShellMessage('');
    setSigningOut(true);

    try {
      await signOut();
      requestIdRef.current += 1;
      activeGenerationRef.current = 0;
      setSession(signedOutSession);
    } catch (error) {
      setShellMessage(error.message || 'Unable to sign out right now. Try again.');
    } finally {
      setSigningOut(false);
    }
  }

  const themeIcon = theme === 'light' ? <Moon aria-hidden="true" /> : <Sun aria-hidden="true" />;
  const themeLabel = theme === 'light' ? 'Switch to dark theme' : 'Switch to light theme';

  return (
    <>
      <a className="skip-link" href="#screen-heading">Skip to main content</a>
      <div className="app-shell">
        <header className="topbar">
          <div className="brand-block">
            <div className="brand">
              <CheckSquare aria-hidden="true" />
              <span>Employee checklist</span>
            </div>
            <p className="page-label">{currentPage}</p>
          </div>
          <div className="topbar-actions">
            <button
              aria-label={themeLabel}
              className="icon-button"
              type="button"
              onClick={() => setTheme((current) => (current === 'light' ? 'dark' : 'light'))}
            >
              {themeIcon}
            </button>
            {isSignedIn ? (
              <button
                className="ghost"
                disabled={signingOut}
                type="button"
                onClick={handleSignOut}
              >
                <LogOut aria-hidden="true" />
                {signingOut ? 'Signing out...' : 'Sign out'}
              </button>
            ) : null}
          </div>
        </header>

        {shellMessage ? (
          <p className="shell-alert" role="alert">{shellMessage}</p>
        ) : null}

        <main id="main-content">
          {session.status === 'loading' ? (
            <section className="status-panel" aria-busy="true" aria-labelledby="screen-heading">
              <p className="eyebrow">Private workspace</p>
              <h1 id="screen-heading" ref={headingRef} tabIndex="-1">Loading workspace</h1>
              <p className="intro" role="status">Loading your private task list...</p>
            </section>
          ) : null}

          {session.status === 'loadError' ? (
            <section className="status-panel" aria-labelledby="screen-heading">
              <p className="eyebrow">Private workspace</p>
              <h1 id="screen-heading" ref={headingRef} tabIndex="-1">
                We could not load your tasks
              </h1>
              <p className="error" role="alert">{session.error}</p>
              <button
                className="primary compact"
                type="button"
                onClick={() => loadTasks({ showLoading: true })}
              >
                Try again
              </button>
            </section>
          ) : null}

          {session.status === 'signedIn' ? (
            <Tasks
              email={session.email}
              headingRef={headingRef}
              sessionGeneration={session.generation}
              tasks={session.tasks}
              onAuthDenied={handleAuthDenied}
              onRefreshTasks={() => loadTasks()}
              onTaskAdded={handleTaskAdded}
              onTaskCompleted={handleTaskCompleted}
            />
          ) : null}

          {session.status === 'signedOut' ? (
            <SignIn headingRef={headingRef} onSignedIn={handleSignedIn} />
          ) : null}
        </main>
      </div>
    </>
  );
}
