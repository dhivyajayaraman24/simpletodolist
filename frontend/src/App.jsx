import { Moon, Sun } from 'lucide-react';
import { useEffect, useState } from 'react';
import { getTasks, signOut } from './api.js';
import SignIn from './SignIn.jsx';
import Tasks from './Tasks.jsx';

export default function App() {
  const [theme, setTheme] = useState('light');
  const [session, setSession] = useState({
    loading: true,
    authenticated: false,
    email: '',
    tasks: [],
  });
  const [message, setMessage] = useState('');

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    let active = true;

    getTasks()
      .then((result) => {
        if (active) {
          setSession({ loading: false, ...result });
        }
      })
      .catch(() => {
        if (active) {
          setSession({
            loading: false,
            authenticated: false,
            email: '',
            tasks: [],
          });
        }
      });

    return () => {
      active = false;
    };
  }, []);

  async function refreshTasks() {
    const result = await getTasks();
    setSession({ loading: false, ...result });
  }

  async function handleSignedIn() {
    setMessage('');
    await refreshTasks();
  }

  async function handleSignOut() {
    setMessage('');
    await signOut();
    setSession({
      loading: false,
      authenticated: false,
      email: '',
      tasks: [],
    });
  }

  const themeIcon = theme === 'light' ? <Moon aria-hidden="true" /> : <Sun aria-hidden="true" />;
  const themeLabel = theme === 'light' ? 'Switch to dark theme' : 'Switch to light theme';

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Private workspace</p>
          <h1>Employee To-Do List</h1>
        </div>
        <button
          aria-label={themeLabel}
          className="icon-button"
          type="button"
          onClick={() => setTheme((current) => (current === 'light' ? 'dark' : 'light'))}
        >
          {themeIcon}
        </button>
      </header>

      <section className="workspace" aria-busy={session.loading}>
        <aside className="illustration" aria-hidden="true">
          <div className="check-panel">
            <span />
            <span />
            <span />
          </div>
        </aside>

        <div className="surface">
          {session.loading ? (
            <p className="muted">Loading your workspace...</p>
          ) : session.authenticated ? (
            <Tasks
              email={session.email}
              initialTasks={session.tasks}
              onSignOut={handleSignOut}
            />
          ) : (
            <SignIn message={message} setMessage={setMessage} onSignedIn={handleSignedIn} />
          )}
        </div>
      </section>
    </main>
  );
}
