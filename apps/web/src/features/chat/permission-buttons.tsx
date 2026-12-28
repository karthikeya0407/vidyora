"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { post } from "@/lib/api";

function useSwitch(path: string, then?: string) {
  const router = useRouter();
  const [busy, startSaving] = useTransition();
  const [problem, setProblem] = useState<string | null>(null);
  const press = () =>
    startSaving(async () => {
      setProblem(null);
      const result = await post(path);
      if (result.ok) {
        if (then) router.replace(then);
        router.refresh();
      } else setProblem(result.message);
    });
  return { busy, problem, press };
}

export function TurnOn() {
  const { busy, problem, press } = useSwitch("/chats/turn-on");
  return (
    <div className="mt-6 space-y-4">
      <Button onClick={press} disabled={busy}>
        {busy ? "Turning on" : "I agree, turn on the AI"}
      </Button>
      <Notice>{problem}</Notice>
    </div>
  );
}

export function TurnOff() {
  const [sure, setSure] = useState(false);
  const { busy, problem, press } = useSwitch("/chats/turn-off", "/chat");
  if (!sure) {
    return (
      <Button look="quiet" onClick={() => setSure(true)}>
        Turn off the AI
      </Button>
    );
  }
  return (
    <div className="space-y-5 rounded-2xl border-2 border-dashed border-evergreen/75 p-6">
      <p className="text-lg">
        <strong>This cannot be undone.</strong> All your chats, and what you asked the chat to remember, will be deleted
        from VIDYORA. Your assignments and their feedback stay.
      </p>
      <div className="flex flex-wrap gap-4">
        <Button onClick={press} disabled={busy} autoFocus>
          {busy ? "Deleting" : "Turn off and delete"}
        </Button>
        <Button look="quiet" onClick={() => setSure(false)} disabled={busy}>
          Keep it on
        </Button>
      </div>
      <Notice>{problem}</Notice>
    </div>
  );
}
