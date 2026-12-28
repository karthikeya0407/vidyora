"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Notice } from "@/components/ui/notice";
import { put } from "@/lib/api";
import { Notes } from "./notes";
import { PageView } from "./page-view";
import { nearestPage, type Pdf } from "./pdf";
import { useDocument } from "./use-document";

const ZOOMS = [1, 1.25, 1.5, 2, 3];
const buttonStyle =
  "min-h-11 min-w-11 rounded-full border-2 border-evergreen/50 text-lg sm:px-4 font-semibold hover:border-evergreen disabled:opacity-50 disabled:hover:border-evergreen/50";

export function Reader({ pdf }: { pdf: Pdf }) {
  const { file, problem } = useDocument(`/api/pdfs/${pdf.id}/file`) ?? {};
  const top = useRef<HTMLDivElement>(null);
  const [wanted, setWanted] = useState(pdf.page);
  const [zoom, setZoom] = useState(0);
  const pages = file?.numPages ?? pdf.pages ?? 1;
  const page = Math.min(wanted, pages);
  const placeLost = useKeptPlace(pdf.id, page, file?.numPages);

  function go(to: number) {
    setWanted(to);
    // Start at the top of the new page, but don't move someone who can already see it.
    if (top.current && top.current.getBoundingClientRect().top < 0) top.current.scrollIntoView();
  }

  return (
    <div className="mt-8 grid items-start gap-x-10 gap-y-12 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <div ref={top} className="min-w-0 space-y-4">
        <div className="sticky top-0 z-10 flex items-center gap-2 bg-white py-2 sm:gap-3">
          <button type="button" aria-label="Previous page" onClick={() => go(page - 1)} disabled={!file || page <= 1} className={buttonStyle}>
            <span className="sm:hidden">‹</span>
            <span className="hidden sm:inline">Previous</span>
          </button>
          <form
            key={page}
            onSubmit={(event) => {
              event.preventDefault();
              const input = event.currentTarget.elements.namedItem("page") as HTMLInputElement;
              const to = nearestPage(input.value, pages);
              input.value = String(to ?? page);
              if (to) go(to);
            }}
            className="flex items-center gap-2 text-lg"
          >
            <label>
              <span className="sr-only sm:not-sr-only">Page </span>
              <input
                name="page"
                type="text"
                inputMode="numeric"
                defaultValue={page}
                disabled={!file}
                onBlur={(event) => event.currentTarget.form?.requestSubmit()}
                className="h-11 w-14 sm:w-16 rounded-lg border-2 border-slate bg-white text-center"
              />
            </label>
            {file && <span className="whitespace-nowrap">of {pages}</span>}
          </form>
          <button type="button" aria-label="Next page" onClick={() => go(page + 1)} disabled={!file || page >= pages} className={buttonStyle}>
            <span className="sm:hidden">›</span>
            <span className="hidden sm:inline">Next</span>
          </button>
          <span className="ml-auto flex gap-2">
            <button type="button" aria-label="Smaller" onClick={() => setZoom(zoom - 1)} disabled={!file || zoom === 0} className={buttonStyle}>
              −
            </button>
            <button type="button" aria-label="Larger" onClick={() => setZoom(zoom + 1)} disabled={!file || zoom === ZOOMS.length - 1} className={buttonStyle}>
              +
            </button>
          </span>
        </div>
        <p role="status" className={file ? "sr-only" : "text-lg text-evergreen/75"}>
          {file ? `Page ${page} of ${pages}` : !problem && "Opening your PDF"}
        </p>
        <Notice>{problem ?? (placeLost && "Your place could not be saved. Check your connection.")}</Notice>
        {file && (
          <Link href={`/chat?pdf=${pdf.id}&page=${page}`} className="inline-flex min-h-11 items-center text-lg font-semibold underline underline-offset-4">
            Ask about this page
          </Link>
        )}
        {file && <PageView file={file} page={page} zoom={ZOOMS[zoom]} />}
      </div>
      <Notes pdfId={pdf.id} page={page} saved={pdf.notes} onGo={(to) => go(Math.min(to, pages))} />
    </div>
  );
}

/** Saves the page one request at a time, so a slow one can never overwrite a newer place. */
function useKeptPlace(id: string, page: number, pages: number | undefined) {
  const latest = useRef<{ page: number; pages: number } | null>(null);
  const saving = useRef(false);
  const [lost, setLost] = useState(false);

  useEffect(() => {
    if (!pages) return;
    latest.current = { page, pages };
    async function save() {
      if (saving.current) return;
      saving.current = true;
      while (latest.current) {
        const place = latest.current;
        latest.current = null;
        setLost(!(await put(`/pdfs/${id}/place`, place)).ok);
      }
      saving.current = false;
    }
    void save();
  }, [id, page, pages]);
  return lost;
}
