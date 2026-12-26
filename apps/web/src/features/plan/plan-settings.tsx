"use client";

import { useOptimistic, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { PrivateForm } from "@/components/ui/private-form";
import { TextField } from "@/components/ui/text-field";
import { post, put } from "@/lib/api";
import { useReady } from "@/lib/use-ready";
import { fullDate, type Plan } from "./plan";
import { useChange } from "./use-change";

const CHOICES = [
  { value: "", label: "A bit of everything" },
  { value: "goal", label: "The steps to my goal" },
  { value: "weak", label: "Practice and my weak topics" },
  { value: "reading", label: "Reading" },
];

export function WhatComesFirst({ saved }: { saved: Plan["first"] }) {
  const ready = useReady();
  const { busy, problem, change } = useChange();
  const [first, setFirst] = useOptimistic(saved ?? "");
  return (
    <div className="mt-6 max-w-md space-y-3">
      <label htmlFor="first" className="block font-semibold">
        What should come first?
      </label>
      <select
        id="first"
        value={first}
        disabled={!ready || busy}
        onChange={({ target: { value } }) =>
          change(() => {
            setFirst(value);
            return put("/plan/first", { first: value || null });
          })
        }
        className="h-13 w-full rounded-lg border-2 border-slate bg-white px-4 text-lg"
      >
        {CHOICES.map(({ value, label }) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
      <Notice>{problem}</Notice>
    </div>
  );
}

export function ExamDate({ exam, today }: { exam: Plan["exam"]; today: string }) {
  const [open, setOpen] = useState(false);
  const { busy, problem, change } = useChange();

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    change(
      () => put("/plan/exam", { name: form.get("name"), day: form.get("day") }),
      () => setOpen(false),
    );
  }

  return (
    <div className="mt-6 max-w-xl">
      <h3 className="font-semibold">Your exam date</h3>
      <p className="mt-1 mb-4 text-evergreen/85">
        {exam
          ? `${exam.name}, ${fullDate(exam.day)}.`
          : "Your plan gives practice more time in the last 30 days, and is shorter the day before. Check the date on the official website."}
      </p>
      {open ? (
        <PrivateForm
          onSubmit={save}
          busy={busy}
          action="Save the date"
          busyLabel="Saving"
          secondary={
            <Button look="quiet" onClick={() => setOpen(false)}>
              Cancel
            </Button>
          }
        >
          <TextField
            label="Which exam?"
            name="name"
            defaultValue={exam?.name}
            maxLength={100}
            required
            autoFocus
            autoComplete="off"
          />
          <TextField label="Exam day" name="day" type="date" defaultValue={exam?.day} min={today} required />
          <Notice>{problem}</Notice>
        </PrivateForm>
      ) : (
        <div className="space-y-3">
          <div className="flex flex-wrap gap-3">
            <Button look="quiet" disabled={busy} onClick={() => setOpen(true)}>
              {exam ? "Change the exam" : "Add your exam date"}
            </Button>
            {exam && (
              <Button look="quiet" disabled={busy} onClick={() => change(() => post("/plan/exam/remove"))}>
                Remove the exam
              </Button>
            )}
          </div>
          <Notice>{problem}</Notice>
        </div>
      )}
    </div>
  );
}
