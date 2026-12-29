"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { Button, buttonStyle } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { TextArea } from "@/components/ui/text-area";
import { TextField } from "@/components/ui/text-field";
import { day } from "@/features/careers/sources";
import { post, put } from "@/lib/api";
import { useAutosave } from "@/lib/use-autosave";
import { useReady } from "@/lib/use-ready";
import type { ProjectPage, Work } from "./project";

const NOTHING: Work = { steps: [], result: "", link: "" };

/** The steps, what the student made, and the way to their resume. Saves by itself. */
export function Workspace({ page: { project, work: saved, in_resume } }: { page: ProjectPage }) {
  const router = useRouter();
  const ready = useReady();
  const path = `/projects/${project.id}`;
  const { state, problem, changed, stop } = useAutosave<Work & { finished: boolean }>(
    `${path}/work`,
    ({ steps, result, link }) => change({ steps, result, link }),
  );
  const [work, setWork] = useState<Work>(
    saved ? { steps: saved.steps, result: saved.result, link: saved.link } : NOTHING,
  );
  const [started, setStarted] = useState(saved !== null);
  const finished = Boolean(saved?.finished_at);
  const [sending, setSending] = useState(false);
  const [refreshing, startRefreshing] = useTransition();
  const busy = sending || refreshing;
  const [asking, setAsking] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);

  function change(part: Partial<Work>) {
    const now = { ...work, ...part };
    setWork(now);
    setStarted(true);
    changed({ ...now, finished });
  }

  /** Does one thing at a time, after the words on the page are safe. */
  async function act(what: () => ReturnType<typeof post>, then?: () => void) {
    setFailed(null);
    setSending(true);
    const result = await what();
    setSending(false);
    if (!result.ok) return setFailed(result.message);
    then?.();
    startRefreshing(() => router.refresh());
  }

  const finish = (wanted: boolean) =>
    act(async () => {
      await stop();
      const result = await put(`${path}/work`, { ...work, finished: wanted });
      // The words were taken from the automatic saving, so give them back.
      if (!result.ok) changed({ ...work, finished });
      return result;
    });

  const addToResume = () =>
    act(async () => {
      await stop();
      const result = await put(`${path}/work`, { ...work, finished: true });
      return result.ok ? post(`${path}/add-to-resume`) : result;
    });

  const remove = () =>
    act(
      async () => {
        await stop();
        return post(`${path}/remove-work`);
      },
      () => {
        setWork(NOTHING);
        setStarted(false);
        setAsking(false);
      },
    );

  return (
    <fieldset disabled={!ready || busy} className="min-w-0 space-y-4 text-lg">
      <legend className="sr-only">Your work</legend>
      <section aria-labelledby="steps" className="panel overflow-clip">
        <div className="flex flex-wrap items-baseline justify-between gap-x-6 px-5 pt-5 pb-3 sm:px-6">
          <h2 id="steps" className="text-xl font-semibold">
            Steps
          </h2>
          <p className="text-evergreen/75">
            {work.steps.length} of {project.steps.length} done
          </p>
        </div>
        <ol className="divide-y divide-evergreen/10 border-t border-evergreen/10">
          {project.steps.map(({ key, title, how }) => (
            <li key={key}>
              <label className="flex cursor-pointer items-start gap-4 px-5 py-4 hover:bg-mist sm:px-6">
                <input
                  type="checkbox"
                  checked={work.steps.includes(key)}
                  onChange={({ target }) =>
                    change({ steps: target.checked ? [...work.steps, key] : work.steps.filter((one) => one !== key) })
                  }
                  className="mt-1 size-5 shrink-0 accent-ocean"
                />
                <span>
                  <strong className="block font-semibold">{title}</strong>
                  {how}
                </span>
              </label>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="made" className="panel space-y-5 p-5 sm:p-6">
        <div className="flex flex-wrap items-baseline justify-between gap-x-6">
          <h2 id="made" className="text-xl font-semibold">
            What you made
          </h2>
          <p role="status" className="text-evergreen/75">
            {state}
          </p>
        </div>
        <TextArea
          label="Tell it in two or three lines"
          hint="One point on each line: what you made, what you did yourself, and what came out of it. Write only what is true. An interviewer may ask."
          rows={5}
          maxLength={600}
          value={work.result}
          onChange={(result) => change({ result })}
        />
        <TextField
          label="Link"
          hint="If it is online. Otherwise leave it empty."
          autoComplete="off"
          maxLength={120}
          value={work.link}
          onChange={({ target }) => change({ link: target.value })}
        />
        <Notice>{failed ?? problem}</Notice>
        {finished ? (
          <>
            <p className="font-semibold">
              Finished{saved?.finished_at && ` on ${day(saved.finished_at)}`}. You marked this yourself. VIDYORA has not
              checked it.
            </p>
            <div className="flex flex-wrap gap-3">
              {in_resume ? (
                <Link href="/resume" className={buttonStyle()}>
                  Open your resume
                </Link>
              ) : (
                <Button onClick={() => void addToResume()}>Add to my resume</Button>
              )}
              <Button look="quiet" onClick={() => void finish(false)}>
                Not finished yet
              </Button>
            </div>
            {in_resume && <p>It is in your resume. If you change the words here, change them there too.</p>}
          </>
        ) : (
          <Button onClick={() => void finish(true)} disabled={!ready || busy || !work.result.trim()}>
            I finished it
          </Button>
        )}
        {started &&
          (asking ? (
            <div role="group" aria-label="Remove my work" className="space-y-3">
              <p>Remove your ticks and words for this project? You can’t undo this. Your resume does not change.</p>
              <div className="flex flex-wrap gap-3">
                <Button onClick={() => void remove()}>Yes, remove it</Button>
                <Button look="quiet" onClick={() => setAsking(false)}>
                  Keep it
                </Button>
              </div>
            </div>
          ) : (
            <button
              type="button"
              onClick={() => setAsking(true)}
              className="block min-h-11 font-semibold underline underline-offset-4"
            >
              Remove my work
            </button>
          ))}
      </section>
    </fieldset>
  );
}
