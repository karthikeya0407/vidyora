import { STATUS_NAMES, type Fact } from "./career";

export function SourceLink({ fact: { status, source } }: { fact: Fact }) {
  return (
    <p className="mt-2 text-evergreen/75">
      {STATUS_NAMES[status]}
      {source && (
        <>
          :{" "}
          <a href={source.url} target="_blank" rel="noreferrer" className="underline underline-offset-4 hover:text-evergreen">
            {source.publisher}
            <span className="sr-only"> (opens in a new tab)</span>
          </a>
        </>
      )}
    </p>
  );
}

/** Each source once, with how old it is and when we last read it. */
export function Sources({ facts }: { facts: Fact[] }) {
  const sources = new Map(facts.flatMap(({ source }) => (source ? [[source.url, source]] : [])));
  return (
    <>
      <h3 className="text-xl font-semibold">Where these facts come from</h3>
      <ul className="mt-2 space-y-2 text-evergreen/85">
        {[...sources.values()].map(({ url, publisher, title, dated, checked_on }) => (
          <li key={url}>
            {publisher}: {title}. {dated ? `Dated ${dated}` : "The page has no date"}. We read it on {day(checked_on)}.
          </li>
        ))}
      </ul>
    </>
  );
}

export const day = (date: string) =>
  new Date(date).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
