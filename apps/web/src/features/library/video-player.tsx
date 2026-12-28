"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { useReady } from "@/lib/use-ready";

/** Nothing is asked from YouTube until the student presses play. */
export function VideoPlayer({ src, title }: { src: string; title: string }) {
  const ready = useReady();
  const [playing, setPlaying] = useState(false);
  // Next.js keeps the last pages hidden, not closed. Without this the sound would go on after leaving.
  useEffect(() => () => setPlaying(false), []);

  return (
    <div className="aspect-video min-h-60 w-full bg-slate text-white">
      {playing ? (
        <iframe
          src={src}
          title={title}
          allow="autoplay; encrypted-media; fullscreen; picture-in-picture"
          referrerPolicy="strict-origin-when-cross-origin"
          className="size-full"
        />
      ) : (
        <div className="grid h-full place-content-center justify-items-center gap-4 p-5 text-center text-lg">
          <Button onClick={() => setPlaying(true)} disabled={!ready}>
            Play the video
          </Button>
          <p className="max-w-prose">It comes from YouTube, which may show ads and learns that you are watching.</p>
        </div>
      )}
    </div>
  );
}
