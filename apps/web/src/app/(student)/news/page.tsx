import type { Metadata } from "next";
import { Suspense } from "react";
import type { News } from "@/features/news/news";
import { NewsList } from "@/features/news/news-list";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "News | VIDYORA" };

export default function NewsPage() {
  return (
    <>
      <h1 className="type-display text-3xl sm:text-4xl">News</h1>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        Notices about exams, colleges and science, straight from official websites. Each title opens the original
        notice, so read it there before you act.
      </p>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening the news</p>}>
        <Items />
      </Suspense>
    </>
  );
}

async function Items() {
  return <NewsList {...await readPrivate<News>("/news")} />;
}
