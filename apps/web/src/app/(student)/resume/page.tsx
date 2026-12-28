import type { Metadata } from "next";
import { Suspense } from "react";
import { Editor } from "@/features/resume/editor";
import type { ResumePage } from "@/features/resume/resume";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Resume | VIDYORA" };

export default function Page() {
  return (
    <>
      <div className="print:hidden">
        <h1 className="type-display text-3xl sm:text-4xl">Resume</h1>
        <p className="mt-4 max-w-prose text-lg text-evergreen/85">
          Fill in what you have, then save it as a PDF. Only you can see it here. Leave out your date of birth, photo,
          religion, caste and identity numbers.
        </p>
      </div>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening your resume</p>}>
        <Written />
      </Suspense>
    </>
  );
}

async function Written() {
  const start = await readPrivate<ResumePage>("/resume");
  // Next.js can show an earlier copy of this page again. A finished project or a new profile answer
  // may have changed the resume since, and typing on the old copy would write over it.
  return <Editor key={JSON.stringify(start)} start={start} />;
}
