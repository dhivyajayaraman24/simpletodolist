import { Check } from 'lucide-react';

export default function TaskCard({
  task,
  disabled,
  error,
  pending,
  onComplete,
  ref,
}) {
  const statusText = task.completed ? 'Complete' : 'Open';

  return (
    <li ref={ref} className="task-card" tabIndex="-1">
      <div className="task-info">
        <h3>{task.title}</h3>
        <span className={task.completed ? 'tag complete' : 'tag open'}>
          {statusText}
        </span>
      </div>
      {!task.completed ? (
        <div className="task-actions">
          <button
            aria-label={`Mark complete: ${task.title}`}
            className="ghost"
            disabled={disabled}
            type="button"
            onClick={() => onComplete(task)}
          >
            <Check aria-hidden="true" />
            {pending ? 'Marking...' : 'Mark complete'}
          </button>
        </div>
      ) : null}
      {error ? (
        <p className="error task-error" role="alert">{error}</p>
      ) : null}
    </li>
  );
}
