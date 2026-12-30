import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { DeletePdf } from "@/features/pdfs/delete-pdf";
import type { Pdf } from "@/features/pdfs/pdf";
import { Reader } from "@/features/pdfs/reader";
import { readPrivate } from "@/lib/backend";

type Params = Promise<{ id: string }>;

// Read for the title and again for the page. Next.js asks the backend only once.
async function readPdf(params: Params) {
  const { id } = await params;
  if (!/^[0-9a-f-]{36}$/.test(id)) notFound();
  return readPrivate<Pdf>(`/pdfs/${id}`);
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  return { title: `${(await readPdf(params)).title} | VIDYORA` };
}

export default function PdfPage({ params }: { params: Params }) {
  return (
    <>
      <Link href="/learn/pdfs" className="text-lg font-semibold underline underline-offset-4">
        Your PDFs
      </Link>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening your PDF</p>}>
        <OnePdf params={params} />
      </Suspense>
    </>
  );
}

async function OnePdf({ params }: { params: Params }) {
  const { id } = await params;
  const pdf = await readPdf(params);
  return (
    <>
      <h1 className="type-display mt-6 text-3xl break-words sm:text-4xl">{pdf.title}</h1>
      <Reader key={id} pdf={pdf} />
      <div className="mt-12 flex flex-wrap items-start gap-x-8 gap-y-3 text-lg">
        <a href={`/api/pdfs/${id}/file`} download={`${pdf.title}.pdf`} className="py-2 underline underline-offset-4">
          Download this PDF
        </a>
        <DeletePdf id={id} />
      </div>
    </>
  );
}
