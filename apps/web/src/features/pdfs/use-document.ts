import type { PDFDocumentProxy } from "pdfjs-dist";
import { useEffect, useState } from "react";

export const loadReader = () => import("pdfjs-dist/legacy/build/pdf.mjs");

export type Opened = { file: PDFDocumentProxy; problem?: never } | { file?: never; problem: string } | null;

const PROBLEMS: Record<string, string> = {
  PasswordException: "This PDF is locked with a password, so it can’t be opened here. Add a copy without a password.",
  InvalidPDFException: "This PDF is damaged and can’t be opened. Try adding it again from the original.",
};

/** Opens a PDF inside the student's own browser. Null while it is loading. */
export function useDocument(url: string): Opened {
  const [opened, setOpened] = useState<Opened>(null);
  useEffect(() => {
    let left = false;
    let close = () => {};
    async function open() {
      try {
        const { getDocument, GlobalWorkerOptions } = await loadReader();
        if (left) return;
        GlobalWorkerOptions.workerSrc = "/pdfjs/pdf.worker.min.mjs";
        const loading = getDocument({
          url,
          cMapUrl: "/pdfjs/cmaps/",
          standardFontDataUrl: "/pdfjs/standard_fonts/",
          wasmUrl: "/pdfjs/wasm/",
          iccUrl: "/pdfjs/iccs/",
        });
        close = () => void loading.destroy();
        const file = await loading.promise;
        if (!left) setOpened({ file });
      } catch (error) {
        const name = error instanceof Error ? error.name : "";
        if (!left) setOpened({ problem: PROBLEMS[name] ?? "This PDF could not be opened. Check your connection and load the page again." });
      }
    }
    void open();
    return () => {
      left = true;
      close();
      setOpened(null);
    };
  }, [url]);
  return opened;
}
