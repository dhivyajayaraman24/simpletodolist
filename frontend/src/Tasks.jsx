import { ListChecks, Plus, RotateCw } from 'lucide-react';
import { useEffect, useId, useRef, useState } from 'react';
import { createTask } from './api.js';
import TaskCard from './TaskCard.jsx';

function countTasks(tasks) {
  return tasks.reduce(
    (counts, task) => ({
      open: counts.open + (task.completed ? 0 : 1),
      complete: counts.complete + (task.completed ? 1 : 0),
    }),
    { open: 0, complete: 0 },
  );
}

export default function Tasks({
  email,
  headingRef,
  sessionGeneration,
  tasks,
  onAuthDenied,
  onRefreshTasks,
  onTaskAdded,
}) {
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');
  const [feedback, setFeedback] = useState('');
  const [busy, setBusy] = useState(false);
  const [needsRefresh, setNeedsRefresh] = useState(false);
  const mountedRef = useRef(false);
  const titleRef = useRef(null);
  const titleId = useId();
  const errorId = useId();
  const feedbackId = useId();
  const counts = countTasks(tasks);

  useEffect(() => {
    mountedRef.current = true;

    return () => {
      mountedRef.current = false;
    };
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();

    if (busy || needsRefresh) {
      return;
    }

    if (title.trim() === '') {
      setError('Enter a task title.');
      setFeedback('Enter a task title.');
      titleRef.current?.focus();
      return;
    }

    setBusy(true);
    setError('');
    setFeedback('');

    try {
      const task = await createTask(title);
      if (!mountedRef.current || !onTaskAdded(task, sessionGeneration)) {
        return;
      }

      setTitle('');
      setFeedback(`Task added: ${task.title}`);
      window.requestAnimationFrame(() => titleRef.current?.focus());
    } catch (requestError) {
      if (!mountedRef.current) {
        return;
      }

      if (requestError.authDenied) {
        onAuthDenied();
        return;
      }

      setError(requestError.message);
      setFeedback(requestError.message);
      setNeedsRefresh(Boolean(requestError.uncertain));
    } finally {
      if (mountedRef.current) {
        setBusy(false);
      }
    }
  }

  async function handleRefresh() {
    const refreshed = await onRefreshTasks();
    if (refreshed) {
      setNeedsRefresh(false);
      setError('');
      setFeedback('Task list refreshed.');
      titleRef.current?.focus();
    }
  }

  return (
    <section className="workspace-screen" aria-labelledby="screen-heading">
      <header className="list-heading">
        <p className="eyebrow">Private workspace</p>
        <h1 id="screen-heading" ref={headingRef} tabIndex="-1">My tasks</h1>
        <p className="intro">Signed in as <span>{email}</span></p>
      </header>

      <div className="list-layout">
        <section className="composer" aria-labelledby="add-heading">
          <h2 id="add-heading">Add a task</h2>
          <form className="form-stack" noValidate onSubmit={handleSubmit}>
            <div className="field">
              <label htmlFor={titleId}>Task title</label>
              <input
                ref={titleRef}
                aria-describedby={`${errorId} ${feedbackId}`}
                aria-invalid={error === 'Enter a task title.'}
                id={titleId}
                name="title"
                placeholder="e.g. Confirm the supply order"
                type="text"
                value={title}
                onChange={(event) => {
                  setTitle(event.target.value);
                  if (error === 'Enter a task title.') {
                    setError('');
                  }
                }}
              />
              {error ? (
                <p id={errorId} className="error" role="alert">{error}</p>
              ) : (
                <span id={errorId} className="visually-hidden">Task entry status</span>
              )}
            </div>
            <div className="composer-actions">
              <button className="primary action" disabled={busy || needsRefresh} type="submit">
                <Plus aria-hidden="true" />
                {busy ? 'Adding...' : 'Add task'}
              </button>
              {needsRefresh ? (
                <button className="ghost" type="button" onClick={handleRefresh}>
                  <RotateCw aria-hidden="true" />
                  Refresh list
                </button>
              ) : null}
            </div>
          </form>
          <p id={feedbackId} className="visually-hidden" role="status">{feedback}</p>
        </section>

        <section className="task-list" aria-labelledby="tasks-heading">
          <div className="tasks-header">
            <h2 id="tasks-heading">Task list</h2>
            <span className="count">{counts.open} open · {counts.complete} complete</span>
          </div>

          {tasks.length === 0 ? (
            <div className="empty-state">
              <ListChecks aria-hidden="true" />
              <h3>No tasks yet</h3>
              <p>Enter a task title and select Add task to get started.</p>
            </div>
          ) : (
            <ul className="task-items">
              {tasks.map((task) => (
                <TaskCard key={task.id} task={task} />
              ))}
            </ul>
          )}
        </section>
      </div>
    </section>
  );
}
