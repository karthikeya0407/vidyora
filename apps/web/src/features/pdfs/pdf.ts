export type Note = { id: string; page: number; text: string };

/** These must match apps/api/src/vidyora/modules/pdfs/schemas.py */
export type PdfSummary = {
  id: string;
  title: string;
  size: number;
  page: number;
  pages: number | null;
  added_at: string;
};
export type Pdf = PdfSummary & { notes: Note[] };
export type Shelf = { pdfs: PdfSummary[]; used: number; space: number; largest_file: number };

/** Never "0 MB" for a file that takes up space. */
export function megabytes(bytes: number) {
  const size = bytes / 1024 / 1024;
  if (size > 0 && size < 0.1) return "less than 0.1 MB";
  return `${size.toLocaleString("en-IN", { maximumFractionDigits: size < 10 ? 1 : 0 })} MB`;
}

/** The page closest to what was typed, or null if it wasn't a number. */
export function nearestPage(typed: string, pages: number) {
  const page = Math.round(Number(typed));
  return typed.trim() && Number.isFinite(page) ? Math.min(Math.max(page, 1), pages) : null;
}

export const inPageOrder = (notes: Note[]) => notes.toSorted((a, b) => a.page - b.page);
