import type { PDFDocumentProxy } from "pdfjs-dist";
import { LONG_SIDE, toJpeg } from "@/lib/jpeg";

/** Draws one page as a JPEG picture, in the student's own browser. */
export async function drawPage(file: PDFDocumentProxy, page: number): Promise<string> {
  const sheet = await file.getPage(page);
  const { width, height } = sheet.getViewport({ scale: 1 });
  const viewport = sheet.getViewport({ scale: LONG_SIDE / Math.max(width, height) });
  const canvas = document.createElement("canvas");
  canvas.width = Math.floor(viewport.width);
  canvas.height = Math.floor(viewport.height);
  await sheet.render({ canvas, viewport }).promise;
  return toJpeg(canvas);
}
