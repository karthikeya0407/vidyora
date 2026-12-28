"use client";

import { useId, useState } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { TextField } from "@/components/ui/text-field";
import { create } from "@/lib/api";
import { useReady } from "@/lib/use-ready";
import {
  EMPTY,
  fileName,
  LINE,
  LINES,
  MOST_ENTRIES,
  type Entry,
  type Resume,
  type ResumePage,
  type Section,
} from "./resume";
import { Sheet } from "./sheet";
import { useAutosave } from "./use-autosave";

type Words = { title: string; hint: string; one: string } & Record<keyof Entry, [label: string, hint?: string]>;

const SECTIONS: Record<Section, Words> = {
  education: {
    title: "Education",
    hint: "Put the newest first.",
    one: "course",
    what: ["Course or class", "Such as “BCom, second year” or “Class 12, MPC”"],
    where: ["School or college"],
    when: ["Years", "Such as “2024 to 2027”"],
    details: ["Marks or subjects", "Only if they help you"],
  },
  experience: {
    title: "Experience",
    hint: "No job yet? You can leave this out. Training, volunteering and helping in a family shop count too.",
    one: "experience",
    what: ["What you were", "Such as “Volunteer teacher”"],
    where: ["Where"],
    when: ["When", "Such as “June to August 2026”"],
    details: ["What you did", "One point on each line. Start with an action, such as “Taught 20 children to read”."],
  },
  projects: {
    title: "Projects",
    hint: "Something you made, in class or by yourself.",
    one: "project",
    what: ["Project name"],
    where: ["Where or link", "Such as your college, or a web address"],
    when: ["When"],
    details: ["What it does and what your part was", "One point on each line"],
  },
};

export function Editor({ start }: { start: ResumePage }) {
  const id = useId();
  const ready = useReady();
  const [resume, setResume] = useState(start.resume);
  const [saved, setSaved] = useState(start.saved);
  const [clearing, setClearing] = useState<"" | "asking" | "busy">("");
  const [notCleared, setNotCleared] = useState<string | null>(null);
  const { state, problem, changed, stop } = useAutosave();

  function change(part: Partial<Resume>) {
    const now = { ...resume, ...part };
    setResume(now);
    setSaved(true);
    changed(now);
  }

  const line = (key: "name" | "headline" | "phone" | "email" | "city" | "link") => ({
    value: resume[key],
    maxLength: LINE,
    onChange: (event: React.ChangeEvent<HTMLInputElement>) => change({ [key]: event.target.value }),
  });
  const lines = (key: "about" | "skills" | "languages" | "achievements") => ({
    value: resume[key],
    onChange: (text: string) => change({ [key]: text }),
  });

  async function startAgain() {
    setClearing("busy");
    setNotCleared(null);
    await stop();
    const result = await create<ResumePage>("/resume/start-again", {});
    setClearing("");
    if (!result.ok) return setNotCleared(result.message);
    setResume(result.made.resume);
    setSaved(false);
  }

  function saveAsPdf() {
    const title = document.title;
    document.title = fileName(resume.name);
    window.addEventListener("afterprint", () => (document.title = title), { once: true });
    window.print();
  }

  return (
    <div className="mt-6 grid items-start gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)] print:mt-0 print:block">
      <form method="post" onSubmit={(event) => event.preventDefault()} className="print:hidden">
        <fieldset disabled={!ready || clearing === "busy"} className="min-w-0 space-y-4">
          <legend className="sr-only">Your resume</legend>
          <a
            href={`#${id}-preview`}
            className="inline-block min-h-11 py-2 text-lg font-semibold underline underline-offset-4 xl:hidden"
          >
            See your resume
          </a>
          {!saved && (
            <p className="panel p-5 text-lg sm:px-6">
              We started this with what you told us before. Please check it. It is saved when you change something.
            </p>
          )}
          <Panel title="About you">
            <TextField label="Full name" autoComplete="name" {...line("name")} />
            <TextField
              label="One line about you"
              hint="Such as “BCom student looking for an accounts internship”"
              {...line("headline")}
            />
            <TextField label="Phone" type="tel" autoComplete="tel" {...line("phone")} />
            <TextField label="Email" type="email" autoComplete="email" {...line("email")} />
            <TextField
              label="Town and state"
              hint="Your full address is not needed"
              autoComplete="off"
              {...line("city")}
            />
            <TextField
              label="Link to your work"
              hint="Such as LinkedIn or GitHub, if you have one"
              autoComplete="off"
              {...line("link")}
            />
            <Area
              label="About me"
              hint="Two or three sentences: what you study, what you do well and what you want to do"
              {...lines("about")}
            />
          </Panel>
          {(Object.keys(SECTIONS) as Section[]).map((section) => (
            <EntryList
              key={section}
              words={SECTIONS[section]}
              entries={resume[section]}
              onChange={(entries) => change({ [section]: entries })}
            />
          ))}
          <Panel title="Skills and more">
            <Area
              label="Skills"
              hint="Put a comma between them. Write only what you can show or explain in an interview."
              {...lines("skills")}
            />
            <Area
              label="Achievements"
              hint="Prizes, certificates, sports or service. One on each line."
              {...lines("achievements")}
            />
            <Area
              label="Languages you know"
              hint="Such as “English, Hindi (speaking)”"
              rows={2}
              {...lines("languages")}
            />
          </Panel>
        </fieldset>
      </form>

      <section
        id={`${id}-preview`}
        aria-labelledby={`${id}-title`}
        className="min-w-0 scroll-mt-4 xl:sticky xl:top-4 print:static"
      >
        <div className="panel mb-4 space-y-3 p-5 text-lg sm:px-6 print:hidden">
          <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
            <h2 id={`${id}-title`} className="text-xl font-semibold">
              Your resume
            </h2>
            <p role="status" className="text-evergreen/75">
              {state}
            </p>
          </div>
          <Notice>{problem ?? notCleared}</Notice>
          <Button onClick={saveAsPdf} disabled={!ready || !resume.name.trim()}>
            Save as PDF
          </Button>
          <p>
            In the window that opens, choose <strong className="font-semibold">Save as PDF</strong> as the printer. One
            page is best for a student.
          </p>
          {saved &&
            (clearing === "" ? (
              <button
                type="button"
                onClick={() => setClearing("asking")}
                className="min-h-11 font-semibold underline underline-offset-4"
              >
                Delete and start again
              </button>
            ) : (
              <div role="group" aria-label="Delete and start again" className="space-y-3">
                <p>Delete everything you wrote here? You can’t undo this.</p>
                <div className="flex flex-wrap gap-3">
                  <Button onClick={() => void startAgain()} disabled={clearing === "busy"}>
                    {clearing === "busy" ? "Deleting" : "Yes, delete it"}
                  </Button>
                  <Button look="quiet" onClick={() => setClearing("")} disabled={clearing === "busy"}>
                    Keep it
                  </Button>
                </div>
              </div>
            ))}
        </div>
        <Sheet resume={resume} />
      </section>
    </div>
  );
}

function Panel({ title, hint, children }: { title: string; hint?: string; children: React.ReactNode }) {
  const id = useId();
  return (
    <section aria-labelledby={id} className="panel space-y-5 p-5 sm:p-6">
      <div>
        <h2 id={id} className="text-xl font-semibold">
          {title}
        </h2>
        {hint && <p className="mt-1 text-lg text-evergreen/85">{hint}</p>}
      </div>
      {children}
    </section>
  );
}

function EntryList({
  words,
  entries,
  onChange,
}: {
  words: Words;
  entries: Entry[];
  onChange: (entries: Entry[]) => void;
}) {
  const field = (index: number, key: keyof Entry) => {
    const [label, hint] = words[key];
    const set = (text: string) => onChange(entries.map((one, at) => (at === index ? { ...one, [key]: text } : one)));
    return { label, hint, value: entries[index][key], set };
  };
  return (
    <Panel title={words.title} hint={words.hint}>
      {entries.map((entry, index) => {
        const { set: setDetails, ...details } = field(index, "details");
        return (
          <fieldset key={index} className="min-w-0 space-y-4 border-t border-evergreen/10 pt-5">
            <legend className="sr-only">{`${words.title} ${index + 1}`}</legend>
            {(["what", "where", "when"] as const).map((key) => {
              const { set, ...rest } = field(index, key);
              return (
                <TextField
                  key={key}
                  {...rest}
                  maxLength={LINE}
                  autoComplete="off"
                  onChange={(event) => set(event.target.value)}
                />
              );
            })}
            <Area {...details} onChange={setDetails} />
            <div className="flex flex-wrap gap-x-6">
              {index > 0 && (
                <Small
                  onClick={() => onChange(entries.with(index - 1, entry).with(index, entries[index - 1]))}
                  name={`Move up ${words.one} ${index + 1}`}
                >
                  Move up
                </Small>
              )}
              <Small
                onClick={() => onChange(entries.filter((_, at) => at !== index))}
                name={`Remove ${words.one} ${index + 1}`}
              >
                Remove
              </Small>
            </div>
          </fieldset>
        );
      })}
      {entries.length < MOST_ENTRIES ? (
        <Button look="quiet" onClick={() => onChange([...entries, EMPTY])}>
          {entries.length ? `Add another ${words.one}` : `Add ${words.one === "experience" ? "" : "a "}${words.one}`}
        </Button>
      ) : (
        <p className="text-lg">That’s the most you can add.</p>
      )}
    </Panel>
  );
}

function Small({ name, onClick, children }: { name: string; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={name}
      className="min-h-11 text-lg font-semibold underline underline-offset-4"
    >
      {children}
    </button>
  );
}

function Area({
  label,
  hint,
  value,
  onChange,
  rows = 4,
}: {
  label: string;
  hint?: string;
  value: string;
  onChange: (text: string) => void;
  rows?: number;
}) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="block text-lg font-semibold">
        {label}
      </label>
      {hint && (
        <p id={`${id}-hint`} className="text-evergreen/75">
          {hint}
        </p>
      )}
      <textarea
        id={id}
        rows={rows}
        maxLength={LINES}
        value={value}
        aria-describedby={hint && `${id}-hint`}
        onChange={(event) => onChange(event.target.value)}
        className="mt-2 block w-full rounded-lg border-2 border-slate bg-white p-3 text-lg leading-relaxed"
      />
    </div>
  );
}
