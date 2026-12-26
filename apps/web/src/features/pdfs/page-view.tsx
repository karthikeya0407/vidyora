import type { PDFDocumentProxy } from "pdfjs-dist";
import { useEffect, useRef, useState } from "react";
import { Notice } from "@/components/ui/notice";
import { loadReader } from "./use-document";

const MOST_PIXELS = 16_000_000; // phones refuse to draw anything larger

/** Draws one page, with its words on top. The old page stays until the new one is ready. */
export function PageView({ file, page, zoom }: { file: PDFDocumentProxy; page: number; zoom: number }) {
  const frame = useRef<HTMLDivElement>(null);
  const paper = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  const [failed, setFailed] = useState<number | null>(null);

  useEffect(() => {
    const watcher = new ResizeObserver(([{ contentRect }]) => setWidth(Math.floor(contentRect.width)));
    watcher.observe(frame.current!);
    return () => watcher.disconnect();
  }, []);

  useEffect(() => {
    if (!width) return;
    let left = false;
    let stop = () => {};
    async function draw() {
      try {
        const [{ TextLayer }, sheet] = await Promise.all([loadReader(), file.getPage(page)]);
        if (left) return;
        const scale = (width / sheet.getViewport({ scale: 1 }).width) * zoom;
        const viewport = sheet.getViewport({ scale });
        const sharpness = Math.min(window.devicePixelRatio || 1, Math.sqrt(MOST_PIXELS / (viewport.width * viewport.height)));
        const canvas = document.createElement("canvas");
        canvas.width = Math.floor(viewport.width * sharpness);
        canvas.height = Math.floor(viewport.height * sharpness);
        canvas.className = "block size-full";
        canvas.ariaHidden = "true";
        const drawing = sheet.render({ canvas, viewport, transform: [sharpness, 0, 0, sharpness, 0, 0] });
        const words = document.createElement("div");
        words.className = "textLayer";
        words.style.setProperty("--total-scale-factor", String(scale));
        const layer = new TextLayer({ textContentSource: sheet.streamTextContent(), container: words, viewport });
        stop = () => {
          drawing.cancel();
          layer.cancel();
        };
        await Promise.all([drawing.promise, layer.render()]);
        if (left || !paper.current) return;
        paper.current.style.width = `${Math.floor(viewport.width)}px`;
        paper.current.style.height = `${Math.floor(viewport.height)}px`;
        paper.current.replaceChildren(canvas, words);
        paper.current.dataset.page = String(page);
        setFailed(null);
      } catch {
        if (!left) setFailed(page);
      }
    }
    void draw();
    return () => {
      left = true;
      stop();
    };
  }, [file, page, zoom, width]);

  return (
    <>
      {failed === page && <Notice>This page could not be shown. The other pages may still work.</Notice>}
      <div ref={frame} role="region" aria-label={`Page ${page}`} tabIndex={0} className="overflow-x-auto rounded-lg border-2 border-evergreen/20 bg-mist">
        <div ref={paper} className="relative mx-auto min-h-96 bg-white" />
      </div>
    </>
  );
}
