export default function TaskCard({ task }) {
  const statusText = task.completed ? 'Complete' : 'Open';

  return (
    <li className="task-card">
      <div className="task-info">
        <h3>{task.title}</h3>
        <span className={task.completed ? 'tag complete' : 'tag open'}>
          {statusText}
        </span>
      </div>
    </li>
  );
}
