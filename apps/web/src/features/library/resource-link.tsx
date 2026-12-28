import Link from "next/link";
import type { Resource } from "./resource";

const link = "font-semibold underline underline-offset-4";

export function ResourceLink({ resource: { id, url, title, publisher, kind } }: { resource: Resource }) {
  return (
    <>
      {kind === "video" ? (
        <Link href={`/learn/videos/${id}`} className={link}>
          {title}
          <span className="sr-only"> (video)</span>
        </Link>
      ) : (
        <a href={url} target="_blank" rel="noreferrer" className={link}>
          {title}
          <span className="sr-only"> (opens in a new tab)</span>
        </a>
      )}
      <p className="text-evergreen/75">{publisher}</p>
    </>
  );
}
