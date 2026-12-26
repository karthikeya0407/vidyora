"use client";

import { useId, useState, useTransition } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { create, post, put } from "@/lib/api";
import { inPageOrder, type Note } from "./pdf";

const boxStyle = "mt-2 w-full rounded-lg border-2 border-slate bg-white p-3 text-lg";
const linkStyle = "py-1 underline underline-offset-4";

export function Notes({ pdfId, page, saved, onGo }: { pdfId: string; page: number; saved: Note[]; onGo: (page: number) => void }) {
  const id = useId();
  const [notes, setNotes] = useState(saved);
  const [text, setText] = useState("");
  const [busy, startSaving] = useTransition();
  const [problem, setProblem] = useState<string | null>(null);

  function add(event: React.SubmitEvent) {
    event.preventDefault();
    if (!text.trim() || busy) return;
    setProblem(null);
    startSaving(async () => {
      const result = await create<Note>(`/pdfs/${pdfId}/notes`, { page, text });
      if (!result.ok) return setProblem(result.message);
      setNotes((now) => inPageOrder([...now, result.made]));
      setText("");
    });
  }

  return (
    <section aria-labelledby={`${id}-title`}>
      <h2 id={`${id}-title`} className="text-2xl font-semibold">
        Your notes
      </h2>
      <form onSubmit={add} className="mt-4">
        <label htmlFor={`${id}-text`} className="text-lg font-semibold">
          New note on page {page}
        </label>
        <textarea
          id={`${id}-text`}
          rows={4}
          maxLength={5000}
          value={text}
          onChange={(event) => setText(event.target.value)}
          className={boxStyle}
        />
        <Button type="submit" className="mt-2" disabled={busy || !text.trim()}>
          {busy ? "Saving" : "Save note"}
        </Button>
        <Notice>{problem}</Notice>
      </form>
      <ul className="mt-6 divide-y-2 divide-evergreen/15">
        {notes.map((note) => (
          <SavedNote
            key={note.id}
            path={`/pdfs/${pdfId}/notes/${note.id}`}
            note={note}
            onGo={onGo}
            onChanged={(text) => setNotes((now) => now.map((one) => (one.id === note.id ? { ...one, text } : one)))}
            onDeleted={() => setNotes((now) => now.filter((one) => one.id !== note.id))}
          />
        ))}
      </ul>
    </section>
  );
}

type SavedNoteProps = { path: string; note: Note; onGo: (page: number) => void; onChanged: (text: string) => void; onDeleted: () => void };

function SavedNote({ path, note, onGo, onChanged, onDeleted }: SavedNoteProps) {
  const [mode, setMode] = useState<"read" | "change" | "delete">("read");
  const [text, setText] = useState(note.text);
  const [busy, startSaving] = useTransition();
  const [problem, setProblem] = useState<string | null>(null);

  const save = () =>
    startSaving(async () => {
      const result = await put(path, { text });
      setProblem(result.ok ? null : result.message);
      if (!result.ok) return;
      onChanged(text.trim());
      setMode("read");
    });
  const remove = () =>
    startSaving(async () => {
      const result = await post(`${path}/delete`);
      if (result.ok) onDeleted();
      else setProblem(result.message);
    });

  return (
    <li className="py-4 text-lg">
      <button type="button" onClick={() => onGo(note.page)} className="py-1 font-semibold underline underline-offset-4">
        Page {note.page}
      </button>
      {mode === "change" ? (
        <>
          <textarea
            aria-label={`Note on page ${note.page}`}
            autoFocus
            rows={4}
            maxLength={5000}
            value={text}
            onChange={(event) => setText(event.target.value)}
            className={boxStyle}
          />
          <p className="flex gap-6">
            <button type="button" onClick={save} disabled={busy || !text.trim()} className={`${linkStyle} font-semibold disabled:opacity-60`}>
              Save changes
            </button>
            <button type="button" onClick={() => setMode("read")} disabled={busy} className={linkStyle}>
              Cancel
            </button>
          </p>
        </>
      ) : (
        <>
          <p className="break-words whitespace-pre-wrap">{note.text}</p>
          {mode === "delete" ? (
            <p className="flex flex-wrap gap-x-6">
              <button type="button" onClick={remove} disabled={busy} autoFocus className={`${linkStyle} font-semibold`}>
                Delete for good
              </button>
              <button type="button" onClick={() => setMode("read")} disabled={busy} className={linkStyle}>
                Keep it
              </button>
            </p>
          ) : (
            <p className="flex gap-6 text-base text-evergreen/85">
              <button
                type="button"
                onClick={() => {
                  setText(note.text);
                  setMode("change");
                }}
                className={linkStyle}
              >
                Change<span className="sr-only"> this note on page {note.page}</span>
              </button>
              <button type="button" onClick={() => setMode("delete")} className={linkStyle}>
                Delete<span className="sr-only"> this note on page {note.page}</span>
              </button>
            </p>
          )}
        </>
      )}
      <Notice>{problem}</Notice>
    </li>
  );
}
