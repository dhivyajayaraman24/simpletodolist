import { LogOut, Plus } from 'lucide-react';
import { useState } from 'react';
import { createTask } from './api.js';
import TaskCard from './TaskCard.jsx';

export default function Tasks({ email, initialTasks, onSignOut }) {
  const [tasks, setTasks] = useState(initialTasks);
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError('');
    setBusy(true);

    try {
      const task = await createTask(title);
      setTasks((current) => [task, ...current]);
      setTitle('');
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="tasks-view">
      <div className="tasks-header">
        <div>
          <p className="eyebrow">Signed in as {email}</p>
          <h2>My tasks</h2>
        </div>
        <button className="ghost" type="button" onClick={onSignOut}>
          <LogOut aria-hidden="true" />
          Sign out
        </button>
      </div>

      <form className="add-task" onSubmit={handleSubmit}>
        <h3>Add a task</h3>
        <label>
          <span>Task title</span>
          <input
            name="title"
            required
            type="text"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
          />
        </label>
        {error ? <p className="error" role="alert">{error}</p> : null}
        <button className="primary" disabled={busy} type="submit">
          <Plus aria-hidden="true" />
          {busy ? 'Adding...' : 'Add task'}
        </button>
      </form>

      <section className="task-list" aria-label="Task list">
        <h3>Task list</h3>
        {tasks.length === 0 ? (
          <p className="empty">No tasks yet. Add your first work task above.</p>
        ) : (
          <div className="cards">
            {tasks.map((task) => (
              <TaskCard key={task.id} task={task} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
