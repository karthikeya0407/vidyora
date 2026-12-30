import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { buttonStyle } from "@/components/ui/button";
import { sum, type PracticeHome } from "@/features/practice/practice";
import { StartButtons } from "@/features/practice/start-buttons";
import { readPrivate } from "@/lib/backend";

type Params = Promise<{ exam: string }>;

// Read for the title and again for the page. Next.js asks the backend only once.
async function readExam(params: Params) {
  const { exam: id } = await params;
  const { exams, open } = await readPrivate<PracticeHome>("/practice");
  return { exam: exams.find((one) => one.id === id) ?? notFound(), open };
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  return { title: `${(await readExam(params)).exam.name} | VIDYORA` };
}

export default function ExamPage({ params }: { params: Params }) {
  return (
    <div className="max-w-4xl">
      <Link href="/practice" className="text-lg font-semibold underline underline-offset-4">
        All practice
      </Link>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening the exam</p>}>
        <Exam params={params} />
      </Suspense>
    </div>
  );
}

async function Exam({ params }: { params: Params }) {
  const { exam, open } = await readExam(params);
  const { name, about, career, notice, url, pass_rule, parts } = exam;
  const minutes = sum(parts.map((part) => part.minutes));
  return (
    <>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">{name}</h1>
      <p className="mt-3 text-lg text-evergreen/85">
        {about}.{" "}
        <Link href={`/careers/${career}`} className="font-semibold underline underline-offset-4">
          See the roadmap to this job
        </Link>
      </p>

      <section aria-labelledby="parts" className="panel mt-6 p-5 sm:p-6">
        <h2 id="parts" className="text-xl font-semibold">
          The parts, in order
        </h2>
        <table className="mt-3 w-full text-left text-lg">
          <thead className="text-evergreen/75">
            <tr>
              {["Part", "Questions", "Marks", "Minutes"].map((title) => (
                <th key={title} scope="col" className="py-2 pr-3 font-normal">
                  {title}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {parts.map((part) => (
              <tr key={part.name} className="border-t border-evergreen/10">
                <th scope="row" className="py-2 pr-3 font-semibold">
                  {part.name}
                </th>
                <td className="pr-3">{part.questions}</td>
                <td className="pr-3">{part.marks}</td>
                <td>{part.minutes}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-3 text-evergreen/75">
          These rules are from the{" "}
          <a href={url} target="_blank" rel="noreferrer" className="underline underline-offset-4">
            {notice}
            <span className="sr-only"> (opens a new tab)</span>
          </a>
          . Read the new notice before you apply, because rules can change. The real exam may put the parts in another
          order.
        </p>
      </section>

      <section aria-labelledby="before" className="panel mt-4 p-5 sm:p-6">
        <h2 id="before" className="text-xl font-semibold">
          Before you start
        </h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-lg">
          <li>A wrong answer loses a quarter of its marks. An empty answer loses nothing.</li>
          <li>Each part has its own clock. When you leave a part, you can’t go back to it.</li>
          <li>Here you can go to the next part early. The real exam may not allow that.</li>
          <li>The clock keeps running if you close the page. Your answers are saved.</li>
          <li>{pass_rule}</li>
          <li>
            We wrote these questions ourselves. The real exam is often harder and has other kinds of questions too.
          </li>
        </ul>
        {open ? (
          <div className="mt-6">
            <p className="mb-4 text-lg font-semibold">Finish your open test first: {open.subject}</p>
            <Link href={`/practice/${open.id}`} className={buttonStyle()}>
              Continue the test
            </Link>
          </div>
        ) : (
          <>
            <StartButtons subject={exam.id} name={name} minutes={minutes} longer={(minutes * 4) / 3} />
            <p className="mt-4 text-evergreen/75">
              The real exam gives extra time only to some candidates with disabilities. The notice says who can get it.
            </p>
          </>
        )}
      </section>
    </>
  );
}
