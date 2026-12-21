export default function TaskCard({ task }) {
  return (
    <article className="task-card">
      <h4>{task.title}</h4>
      <span className={task.completed ? 'tag complete' : 'tag open'}>
        {task.completed ? 'Complete' : 'Open'}
      </span>
    </article>
  );
}
