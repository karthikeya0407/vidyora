"use client";

import { useState, type FormEvent } from "react";
import { post, type ApiFailure } from "@/lib/api";

/** Shared behaviour of the account forms: send once, show problems, stop double clicks. */
export function useForm(path: string, onSuccess: () => void, extra: object = {}) {
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<ApiFailure | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setFailure(null);
    const values = Object.fromEntries(new FormData(event.currentTarget));
    const result = await post(path, { ...values, ...extra });
    if (result.ok) {
      onSuccess();
    } else {
      setFailure(result);
      setBusy(false);
    }
  }

  return { busy, failure, submit };
}
