import type { Task } from "./assignment";

/** What to do. A text to read comes after the task, so students know what to look for. */
export function TaskText({ task: { task, passage } }: { task: Task }) {
  return (
    <>
      <p className="max-w-prose whitespace-pre-line">{task}</p>
      {passage && <p className="mt-4 max-w-prose rounded-lg bg-mist px-4 py-3 leading-relaxed">{passage}</p>}
    </>
  );
}
