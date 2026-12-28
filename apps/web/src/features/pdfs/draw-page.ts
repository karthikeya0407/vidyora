import type { PDFDocumentProxy } from "pdfjs-dist";

// Sharp enough for the AI to read a full book page, for about half a cent.
const LONG_SIDE = 1792;
// Must stay below LARGEST_PICTURE in apps/api/src/vidyora/modules/chat/schemas.py. Base64 is a third longer.
const LONGEST_TEXT = (2 * 1024 * 1024 * 4) / 3;

/** Draws one page as a JPEG picture, in the student's own browser. */
export async function drawPage(file: PDFDocumentProxy, page: number): Promise<string> {
  const sheet = await file.getPage(page);
  const { width, height } = sheet.getViewport({ scale: 1 });
  const viewport = sheet.getViewport({ scale: LONG_SIDE / Math.max(width, height) });
  const canvas = document.createElement("canvas");
  canvas.width = Math.floor(viewport.width);
  canvas.height = Math.floor(viewport.height);
  await sheet.render({ canvas, viewport }).promise;
  for (const quality of [0.85, 0.6, 0.3]) {
    const picture = canvas.toDataURL("image/jpeg", quality);
    if (picture.length < LONGEST_TEXT) return picture;
  }
  throw new Error("This page is too detailed to send");
}
