import type { Resource } from "./resource";

export function ResourceLink({ resource: { url, title, publisher } }: { resource: Resource }) {
  return (
    <>
      <a href={url} target="_blank" rel="noreferrer" className="font-semibold underline underline-offset-4">
        {title}
        <span className="sr-only"> (opens in a new tab)</span>
      </a>
      <p className="text-evergreen/75">{publisher}</p>
    </>
  );
}
