"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { PrivateForm } from "@/components/ui/private-form";
import { post, put, type ApiResult } from "@/lib/api";
import { STEPS, type Step } from "./profile";

/** The shared look and behaviour of every onboarding question. */
export function StepFrame({
  step,
  editing,
  answers,
  children,
}: {
  step: Step;
  /** True when onboarding is finished and the person is changing an answer. */
  editing: boolean;
  answers: () => object;
  children: ReactNode;
}) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const index = STEPS.findIndex(({ id }) => id === step);
  const { title, why, name } = STEPS[index];
  const following = STEPS[index + 1];
  const destination = editing ? "/profile" : following ? `/onboarding/${following.id}` : "/dashboard";

  async function go(request: Promise<ApiResult>) {
    setBusy(true);
    setProblem(null);
    const result = await request;
    // Next.js keeps this page in the background, so it must be usable again after Back.
    setBusy(false);
    if (result.ok) {
      router.push(destination);
      router.refresh();
    } else if (result.code === "invalid_input") {
      setProblem("One of your answers is too long or contains < or >. Change it and try again.");
    } else {
      setProblem(result.message);
    }
  }

  function save(event: FormEvent) {
    event.preventDefault();
    if (!busy) void go(put(`/profile/${step}`, answers()));
  }

  return (
    <div className="max-w-xl">
      {!editing && (
        <div className="mb-10">
          <ol className="flex" aria-label="Your progress">
            {STEPS.map(({ id, name }, position) => (
              <li
                key={id}
                aria-current={position === index ? "step" : undefined}
                className={`flex items-center ${position < STEPS.length - 1 ? "flex-1" : ""}`}
              >
                <span className="sr-only">{name}</span>
                <span
                  aria-hidden="true"
                  className={`size-4 shrink-0 rounded-full border-2 border-bright ${position <= index ? "bg-bright" : ""}`}
                />
                {position < STEPS.length - 1 && (
                  <span
                    aria-hidden="true"
                    className={`flex-1 border-t-2 ${position < index ? "border-bright" : "border-dashed border-evergreen/50"}`}
                  />
                )}
              </li>
            ))}
          </ol>
          <p className="mt-3 text-evergreen/75">
            {name}, question {index + 1} of {STEPS.length}
          </p>
        </div>
      )}
      <h1 className="type-display text-4xl sm:text-5xl">{title}</h1>
      <p className="mt-4 mb-9 text-lg text-evergreen/85">{why}</p>
      <PrivateForm
        onSubmit={save}
        busy={busy}
        action={editing ? "Save changes" : "Save and continue"}
        busyLabel="Saving"
        secondary={
          editing ? (
            <Button look="quiet" onClick={() => router.push("/profile")}>
              Cancel
            </Button>
          ) : (
            <Button look="quiet" disabled={busy} onClick={() => void go(post("/profile/skip", { step }))}>
              Skip
            </Button>
          )
        }
      >
        {children}
        <Notice>{problem}</Notice>
      </PrivateForm>
    </div>
  );
}
