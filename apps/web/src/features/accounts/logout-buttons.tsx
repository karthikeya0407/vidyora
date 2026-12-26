"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { post } from "@/lib/api";
import { openFresh } from "@/lib/open-fresh";

export function LogoutButtons() {
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  async function logout(path: string) {
    setBusy(true);
    setProblem(null);
    const result = await post(path);
    if (result.ok || result.code === "not_logged_in") {
      openFresh("/login");
    } else {
      setProblem(result.message);
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-4">
        <Button look="quiet" disabled={busy} onClick={() => logout("/auth/logout")}>
          Log out
        </Button>
        <Button look="quiet" disabled={busy} onClick={() => logout("/auth/logout-everywhere")}>
          Log out on every device
        </Button>
      </div>
      <Notice>{problem}</Notice>
    </div>
  );
}
