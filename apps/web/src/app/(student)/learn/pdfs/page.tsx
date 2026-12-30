import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { AddPdf } from "@/features/pdfs/add-pdf";
import { megabytes, type Shelf } from "@/features/pdfs/pdf";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Your PDFs | VIDYORA" };

export default function PdfsPage() {
  return (
    <div className="max-w-4xl">
      <Link href="/learn" className="text-lg font-semibold underline underline-offset-4">
        Learn
      </Link>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">Your PDFs</h1>
      <p className="mt-4 text-lg text-evergreen/85">
        Read your own books and class notes here, write notes on any page, and carry on where you stopped. Other students can’t see
        them. Add only PDFs you’re allowed to use.
      </p>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening your PDFs</p>}>
        <YourPdfs />
      </Suspense>
    </div>
  );
}

async function YourPdfs() {
  const { pdfs, used, space, largest_file } = await readPrivate<Shelf>("/pdfs");
  return (
    <>
      <div className="panel mt-6 p-5 sm:p-6">
        <AddPdf largestFile={largest_file} />
        <p className="mt-3 text-evergreen/75">
          Each PDF can be up to {megabytes(largest_file)}. You’ve used {megabytes(used)} of {megabytes(space)}. Photos and pages in your chats count too.
        </p>
      </div>
      {pdfs.length === 0 ? (
        <p className="mt-10 text-xl">You haven’t added a PDF yet.</p>
      ) : (
        <ul className="panel mt-4 divide-y divide-evergreen/10">
          {pdfs.map(({ id, title, page, pages, size }) => (
            <li key={id} className="px-5 py-5 sm:px-6">
              <Link href={`/learn/pdfs/${id}`} className="text-2xl font-semibold break-words underline-offset-4 hover:underline">
                {title}
              </Link>
              <p className="mt-1 text-lg text-evergreen/85">
                {pages ? `Page ${page} of ${pages}` : "Not opened yet"}, {megabytes(size)}
              </p>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
