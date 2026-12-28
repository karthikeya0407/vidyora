"use client";

import { useEffect, useId, useState, useTransition } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { drawPage } from "@/features/pdfs/draw-page";
import { nearestPage } from "@/features/pdfs/pdf";
import { useDocument } from "@/features/pdfs/use-document";
import { post } from "@/lib/api";
import { base64 } from "@/lib/jpeg";
import { useReady } from "@/lib/use-ready";
import { MOST_PAGES, type PagesToSend } from "./chat";

export type PdfToAsk = { id: string; title: string; page: number; company: string; agreed: boolean };

type Props = {
  pdf: PdfToAsk;
  practice: boolean;
  /** Hears the pages once they can be sent, and null while they can't. */
  onReady: (pages: PagesToSend | null) => void;
};

/** Lets the student choose pages of their PDF, and shows exactly what will be sent. */
export function PdfPages({ pdf, practice, onReady }: Props) {
  const id = useId();
  const ready = useReady();
  const { file, problem } = useDocument(`/api/pdfs/${pdf.id}/file`) ?? {};
  const [first, setFirst] = useState(pdf.page);
  const [last, setLast] = useState(pdf.page);
  const [drawn, setDrawn] = useState<{ pages: string; pictures: { page: number; picture: string }[] } | null>(null);
  const [failed, setFailed] = useState<string | null>(null);
  const [agreed, setAgreed] = useState(pdf.agreed);
  const [saving, startSaving] = useTransition();
  const [notSaved, setNotSaved] = useState<string | null>(null);
  const chosen = `${first}-${last}`;
  const shown = drawn?.pages === chosen ? drawn.pictures : null;

  useEffect(() => {
    if (!file) return;
    let left = false;
    async function draw(file: NonNullable<ReturnType<typeof useDocument>>["file"]) {
      try {
        const pictures = [];
        for (let page = first; page <= last; page++) {
          pictures.push({ page, picture: await drawPage(file!, page) });
          if (left) return;
        }
        setDrawn({ pages: chosen, pictures });
      } catch {
        if (!left) setFailed(chosen);
      }
    }
    void draw(file);
    return () => {
      left = true;
    };
  }, [file, first, last, chosen]);

  useEffect(() => {
    if (!agreed || drawn?.pages !== chosen) return;
    const pages = drawn.pictures.map(({ page, picture }) => ({ page, picture: base64(picture) }));
    onReady({ pdf_id: pdf.id, title: pdf.title, pages });
    return () => onReady(null);
  }, [agreed, drawn, chosen, pdf.id, pdf.title, onReady]);

  function choose(name: "first" | "last", input: HTMLInputElement) {
    const now = name === "first" ? first : last;
    const page = nearestPage(input.value, file?.numPages ?? now) ?? now;
    input.value = String(page);
    if (name === "first") {
      setFirst(page);
      setLast(Math.min(Math.max(last, page), page + MOST_PAGES - 1));
    } else {
      setLast(page);
      setFirst(Math.max(Math.min(first, page), page - MOST_PAGES + 1));
    }
  }

  const agree = () =>
    startSaving(async () => {
      const result = await post("/chats/allow-pdf-pages");
      setNotSaved(result.ok ? null : result.message);
      if (result.ok) setAgreed(true);
    });

  return (
    <section
      aria-labelledby={`${id}-title`}
      className="rounded-3xl border-2 border-slate/40 bg-mist p-4 text-lg sm:p-5"
    >
      <div className="flex items-start justify-between gap-4">
        <h2 id={`${id}-title`} className="min-w-0 font-semibold break-words">
          Pages from {pdf.title}
        </h2>
        <Link href="/chat" className="shrink-0 underline underline-offset-4">
          Remove
        </Link>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-x-5 gap-y-2">
        {(["first", "last"] as const).map((name) => (
          <label key={name} className="flex items-center gap-2">
            {name === "first" ? "From page" : "to page"}
            <input
              key={name === "first" ? first : last}
              type="text"
              inputMode="numeric"
              defaultValue={name === "first" ? first : last}
              disabled={!file}
              onBlur={({ currentTarget }) => choose(name, currentTarget)}
              onKeyDown={(event) => {
                if (event.key !== "Enter") return;
                event.preventDefault();
                choose(name, event.currentTarget);
              }}
              className="h-11 w-16 rounded-lg border-2 border-slate bg-white text-center"
            />
          </label>
        ))}
        <span>
          {file && `of ${file.numPages}. `}At most {MOST_PAGES} pages.
        </span>
      </div>
      <Notice>{problem ?? (failed === chosen && "These pages could not be prepared. Choose other pages.")}</Notice>
      <p role="status" className={shown ? "sr-only" : "mt-3"}>
        {shown ? "The pages are ready." : !problem && failed !== chosen && "Getting the pages ready"}
      </p>
      {shown && (
        <ul className="mt-3 flex flex-wrap gap-3">
          {shown.map(({ page, picture }) => (
            <li key={page}>
              {/* eslint-disable-next-line @next/next/no-img-element -- drawn here a moment ago, so there is nothing to load */}
              <img
                src={picture}
                alt={`Page ${page}`}
                className="h-32 w-auto rounded-md border-2 border-evergreen/20 bg-white"
              />
            </li>
          ))}
        </ul>
      )}
      {agreed ? (
        <p className="mt-3">
          {practice
            ? "Practice mode: these pages stay in VIDYORA."
            : `These pages go to ${pdf.company} with your message.`}{" "}
          Don’t choose pages with private details.
        </p>
      ) : (
        <div className="mt-3">
          <p className="font-semibold">Before you send pages for the first time</p>
          <ul className="mt-1 list-disc space-y-1 pl-6">
            <li>
              With the real AI, pictures of the pages you choose go to {pdf.company}, with your question. They go again
              with later messages in the same chat.
            </li>
            <li>The rest of the PDF and its name are not sent.</li>
            <li>VIDYORA keeps the pictures until you delete the chat or the PDF, or turn off the AI.</li>
            <li>Don’t choose pages that show names, marks, addresses, phone numbers or identity numbers.</li>
          </ul>
          <Button onClick={agree} disabled={!ready || saving} className="mt-4">
            {saving ? "Saving" : "I agree, use my pages"}
          </Button>
          <Notice>{notSaved}</Notice>
        </div>
      )}
    </section>
  );
}
