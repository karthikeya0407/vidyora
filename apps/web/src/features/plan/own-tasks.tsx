"use client";

import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { PrivateForm } from "@/components/ui/private-form";
import { TextField } from "@/components/ui/text-field";
import { post } from "@/lib/api";
import { duration, fullDay, type PlanTask } from "./plan";
import { goToTitle, useChange } from "./use-change";

const LENGTHS = [10, 15, 20, 30, 45, 60, 90, 120];

export function AddTask({ today }: { today: string }) {
  const [open, setOpen] = useState(false);
  const { busy, problem, change } = useChange();

  function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const task = { title: form.get("title"), minutes: Number(form.get("minutes")), day: form.get("day") };
    change(
      () => post("/plan/tasks", task),
      () => {
        setOpen(false);
        goToTitle();
      },
    );
  }

  if (!open) {
    return (
      <Button look="quiet" onClick={() => setOpen(true)}>
        Add your own task
      </Button>
    );
  }
  return (
    <PrivateForm
      onSubmit={add}
      busy={busy}
      action="Add the task"
      busyLabel="Adding"
      secondary={
        <Button look="quiet" onClick={() => setOpen(false)}>
          Cancel
        </Button>
      }
    >
      <TextField label="What do you need to do?" name="title" maxLength={100} required autoFocus autoComplete="off" />
      <div className="grid gap-6 sm:grid-cols-2">
        <div>
          <label htmlFor="own-minutes" className="block text-lg font-semibold">
            How long will it take?
          </label>
          <select
            id="own-minutes"
            name="minutes"
            defaultValue={30}
            className="mt-2 h-13 w-full rounded-lg border-2 border-slate bg-white px-4 text-lg"
          >
            {LENGTHS.map((minutes) => (
              <option key={minutes} value={minutes}>
                {duration(minutes)}
              </option>
            ))}
          </select>
        </div>
        <TextField label="Which day?" name="day" type="date" defaultValue={today} min={today} required />
      </div>
      <Notice>{problem}</Notice>
    </PrivateForm>
  );
}

export function Coming({ tasks }: { tasks: PlanTask[] }) {
  return (
    <section aria-labelledby="coming" className="panel mt-4 overflow-clip">
      <h2 id="coming" className="px-5 py-4 text-xl font-semibold sm:px-6">
        Coming up
      </h2>
      <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
        {tasks.map((task) => (
          <li key={task.id} className="flex flex-wrap items-center gap-x-6 px-5 py-3 text-lg sm:px-6">
            <div className="min-w-0 flex-1 basis-60">
              <p className="font-semibold break-words">{task.title}</p>
              <p className="text-evergreen/75">
                {fullDay(task.day)}, {duration(task.minutes)}
              </p>
            </div>
            {task.own && <RemoveTask task={task} />}
          </li>
        ))}
      </ul>
    </section>
  );
}

export function RemoveTask({ task: { id, title } }: { task: PlanTask }) {
  const { busy, problem, change } = useChange();
  return (
    <div className="-my-2">
      <button
        type="button"
        aria-disabled={busy}
        onClick={() => change(() => post(`/plan/tasks/${id}/remove`), goToTitle)}
        className="min-h-11 rounded-lg px-3 font-semibold text-ocean hover:bg-mist"
      >
        Remove<span className="sr-only">: {title}</span>
      </button>
      <Notice>{problem}</Notice>
    </div>
  );
}
