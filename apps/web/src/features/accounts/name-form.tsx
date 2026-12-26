"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Notice } from "@/components/ui/notice";
import { PrivateForm } from "@/components/ui/private-form";
import { TextField } from "@/components/ui/text-field";
import { put } from "@/lib/api";

export function NameForm({ savedName }: { savedName: string }) {
  const router = useRouter();
  const [name, setName] = useState(savedName);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setSaved(false);
    setProblem(null);
    const result = await put("/privacy/name", { display_name: name });
    setBusy(false);
    if (result.ok) {
      setSaved(true);
      router.refresh();
    } else {
      setProblem(result.code === "invalid_input" ? "Enter a name without symbols such as < or >." : result.message);
    }
  }

  return (
    <PrivateForm onSubmit={save} busy={busy} action="Save name" busyLabel="Saving">
      <TextField
        label="Your name"
        value={name}
        onChange={(event) => {
          setName(event.target.value);
          setSaved(false);
        }}
        autoComplete="name"
        maxLength={80}
        required
      />
      <Notice>{problem}</Notice>
      <p role="status" className={saved ? "text-lg" : "sr-only"}>
        {saved && "✓ Name saved"}
      </p>
    </PrivateForm>
  );
}
