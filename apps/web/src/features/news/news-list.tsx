"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { SelectField } from "@/components/ui/select-field";
import { TextField } from "@/components/ui/text-field";
import { useReady } from "@/lib/use-ready";
import { byDay, chosen, TOPICS, type News } from "./news";

const PAGE = 20;
const link = "inline-block min-h-11 py-2 font-semibold underline underline-offset-4";
const time = new Intl.DateTimeFormat("en-IN", { dateStyle: "long", timeStyle: "short", timeZone: "Asia/Kolkata" });

export function NewsList({ today, goal, items, sources }: News) {
  const ready = useReady();
  const [show, setShow] = useState("");
  const [words, setWords] = useState("");
  const [most, setMost] = useState(PAGE);
  const found = chosen(items, show, words);
  const topics = Object.entries(TOPICS).filter(([topic]) => items.some((item) => item.topic === topic));

  return (
    <>
      {items.length > 0 && (
        <fieldset disabled={!ready} className="panel mt-6 grid gap-5 p-5 sm:grid-cols-2 sm:p-6">
          <legend className="sr-only">Choose news</legend>
          <TextField
            label="Search the titles"
            type="search"
            value={words}
            maxLength={100}
            onChange={(event) => {
              setWords(event.target.value);
              setMost(PAGE);
            }}
          />
          <SelectField
            label="Which news?"
            value={show}
            onChange={(value) => {
              setShow(value);
              setMost(PAGE);
            }}
            emptyLabel="All news"
            options={[
              ...(items.some((item) => item.for_goal) ? [{ value: "goal", label: `Exams for my goal: ${goal}` }] : []),
              ...topics.map(([value, label]) => ({ value, label })),
            ]}
          />
        </fieldset>
      )}

      <p role="status" className="mt-8 text-lg">
        {items.length === 0
          ? "We have no news yet. You can read the official websites below."
          : found.length === 0
            ? "No title matches. Try fewer words or choose all news."
            : `${found.length} ${found.length === 1 ? "notice" : "notices"} from the last 60 days`}
      </p>
      <div className="mt-4 space-y-4">
        {byDay(found.slice(0, most), today).map(({ date, title, items: notices }) => (
          <section
            key={date}
            aria-labelledby={`day-${date}`}
            className="panel grid gap-x-8 px-5 py-4 text-lg sm:px-6 lg:grid-cols-[12rem_1fr]"
          >
            <h2 id={`day-${date}`} className="pt-2 font-semibold lg:pt-4">
              {title}
            </h2>
            <ul className="divide-y divide-evergreen/10">
              {notices.map((item) => (
                <li key={item.url} className="py-2">
                  <a href={item.url} target="_blank" rel="noreferrer" className={`${link} wrap-anywhere`}>
                    {item.title}
                    <span className="sr-only"> (opens in a new tab)</span>
                  </a>
                  <p className="text-base text-evergreen/75">
                    {item.source}
                    {item.for_goal && `. About an exam for your goal, ${goal}.`}
                  </p>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      {found.length > most && (
        <div className="mt-6">
          <Button look="quiet" onClick={() => setMost(most + PAGE)}>
            Show older news
          </Button>
        </div>
      )}

      <section aria-labelledby="websites" className="panel mt-10 overflow-clip text-lg">
        <div className="px-5 py-4 sm:px-6">
          <h2 id="websites" className="text-xl font-semibold">
            Where the news comes from
          </h2>
          <p className="mt-1 text-evergreen/85">
            VIDYORA looks at these websites every three hours while it is running, and shows their own titles. Some
            AICTE notices are written for colleges, not students.
          </p>
        </div>
        <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
          {sources.map(({ name, website, read_at, late }) => (
            <li key={website} className="grid gap-x-8 px-5 py-3 sm:px-6 lg:grid-cols-[17rem_1fr]">
              <a href={website} target="_blank" rel="noreferrer" className={link}>
                {name}
                <span className="sr-only"> website (opens in a new tab)</span>
              </a>
              <p className="py-2">
                {read_at ? `Last read on ${time.format(new Date(read_at))}, India time.` : "Not read yet."}
                {late && " Some news may be missing, so look at the website too."}
              </p>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
