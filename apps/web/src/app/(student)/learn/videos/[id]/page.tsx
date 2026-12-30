import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { SaveButton } from "@/components/ui/save-button";
import { day } from "@/features/careers/sources";
import { playerOf, type Resource } from "@/features/library/resource";
import { VideoPlayer } from "@/features/library/video-player";
import { readPrivate } from "@/lib/backend";

type Params = Promise<{ id: string }>;

// Read for the title and again for the page. Next.js asks the backend only once.
async function readVideo(params: Params) {
  return readPrivate<Resource>(`/library/${encodeURIComponent((await params).id)}`);
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  return { title: `${(await readVideo(params)).title} | VIDYORA` };
}

export default function Page({ params }: { params: Params }) {
  return (
    <>
      <Link href="/learn?kind=video" className="text-lg font-semibold underline underline-offset-4">
        Videos for your goal
      </Link>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening the video</p>}>
        <Video params={params} />
      </Suspense>
    </>
  );
}

async function Video({ params }: { params: Params }) {
  const video = await readVideo(params);
  const src = playerOf(video.url);
  if (!src) notFound();
  return (
    <>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">{video.title}</h1>
      <p className="mt-3 text-lg text-evergreen/85">{video.publisher}</p>
      {video.note && <p className="mt-2 max-w-prose text-lg font-semibold">{video.note}</p>}
      <div className="panel mt-6 max-w-5xl overflow-clip">
        <VideoPlayer src={src} title={video.title} />
        <div className="space-y-3 p-5 text-lg sm:p-6">
          <p className="max-w-prose">{video.about}</p>
          {video.url.includes("list=") && (
            <p className="max-w-prose">This is a list of videos. Open the list inside the player to choose one.</p>
          )}
          <div className="flex flex-wrap items-start gap-x-6 gap-y-2">
            <SaveButton path={`/library/${video.id}/saved`} title={video.title} saved={video.saved} />
            <a
              href={video.url}
              target="_blank"
              rel="noreferrer"
              className="inline-block min-h-11 py-2 font-semibold underline underline-offset-4"
            >
              Open on YouTube<span className="sr-only"> (opens in a new tab)</span>
            </a>
          </div>
          <p className="text-base text-evergreen/75">
            We checked on {day(video.checked_on)} that this comes from the publisher’s own channel. A teacher has not
            reviewed it.
          </p>
        </div>
      </div>
    </>
  );
}
