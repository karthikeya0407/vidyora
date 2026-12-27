import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { grouped, type Admissions } from "@/features/admissions/guide";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "College admissions | VIDYORA" };

export default function AdmissionsPage() {
  return (
    <>
      <Link href="/exams" className="text-lg font-semibold underline underline-offset-4">
        Exam calendar
      </Link>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">College admissions</h1>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        An exam gives you a rank, not a seat. To get a seat you register again, list the colleges you want and answer in
        time. This is called counselling. Each guide shows the steps, fees and papers for one group of colleges.
      </p>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening the guides</p>}>
        <Guides />
      </Suspense>
    </>
  );
}

async function Guides() {
  const admissions = await readPrivate<Admissions>("/admissions");
  return (
    <div className="mt-8 space-y-4">
      {grouped(admissions).map((group) => (
        <section key={group.id} aria-labelledby={group.id} className="panel overflow-clip">
          <h2 id={group.id} className="px-5 py-4 text-xl font-semibold sm:px-6">
            {group.title}
          </h2>
          <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
            {group.guides.map(({ id, title, run_by, gives, based_on }) => (
              <li key={id} className="grid gap-x-8 gap-y-2 px-5 py-5 text-lg sm:px-6 lg:grid-cols-[17rem_1fr]">
                <div className="lg:-mt-2">
                  <h3 className="font-semibold">
                    <Link
                      href={`/admissions/${id}`}
                      className="inline-block min-h-11 py-2 underline underline-offset-4"
                    >
                      {title}
                    </Link>
                  </h3>
                  <p className="text-evergreen/75">Run by {run_by}</p>
                </div>
                <div>
                  <p>{gives}</p>
                  <p className="mt-1 text-evergreen/75">{based_on}</p>
                </div>
              </li>
            ))}
          </ul>
        </section>
      ))}
      <p className="panel p-5 text-lg sm:p-6">
        <strong className="font-semibold">Not here yet:</strong> Telangana’s engineering, pharmacy, MBA and polytechnic
        admissions. Their official websites did not open when we looked. Other states, private colleges and other
        universities also have their own admissions. Ask the college which website it uses.
      </p>
    </div>
  );
}
