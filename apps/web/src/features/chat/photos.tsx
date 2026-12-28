"use client";

import { useCallback, useId, useRef, useState, useTransition } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { post } from "@/lib/api";
import { LONG_SIDE, toJpeg } from "@/lib/jpeg";
import { MOST_PHOTOS } from "./chat";
import { Icon } from "./icon";

/** Makes a photo smaller. Drawing it again also leaves out hidden details, such as where it was taken. */
async function shrink(file: File): Promise<string> {
  const photo = await createImageBitmap(file);
  try {
    const scale = Math.min(1, LONG_SIDE / Math.max(photo.width, photo.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(photo.width * scale));
    canvas.height = Math.max(1, Math.round(photo.height * scale));
    const pen = canvas.getContext("2d")!;
    pen.imageSmoothingQuality = "high";
    pen.fillStyle = "white"; // for pictures with see-through parts
    pen.fillRect(0, 0, canvas.width, canvas.height);
    pen.drawImage(photo, 0, 0, canvas.width, canvas.height);
    return toJpeg(canvas);
  } finally {
    photo.close();
  }
}

/** The photos that will go with the next message. */
export function usePhotos() {
  const [photos, setPhotos] = useState<string[]>([]);
  const [preparing, setPreparing] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  // Photos that are ready too late, after the student opened another chat, belong nowhere.
  const visit = useRef(0);

  async function add(files: File[]) {
    if (!files.length || preparing) return;
    const now = visit.current;
    setPreparing(true);
    setProblem(null);
    const room = MOST_PHOTOS - photos.length;
    const made: string[] = [];
    let failed = false;
    // One at a time, because a phone has little memory.
    for (const file of files.slice(0, room)) {
      try {
        made.push(await shrink(file));
      } catch {
        failed = true;
      }
    }
    if (visit.current !== now) return;
    setPhotos((before) => [...before, ...made]);
    setPreparing(false);
    if (failed) setProblem("A photo could not be opened. Try a JPEG or PNG photo, or take a screenshot of it.");
    else if (files.length > room) setProblem(`A message can have at most ${MOST_PHOTOS} photos.`);
  }

  const clear = useCallback(() => {
    visit.current++;
    setPhotos([]);
    setPreparing(false);
    setProblem(null);
  }, []);

  const remove = (index: number) => setPhotos((before) => before.filter((_, at) => at !== index));
  return { photos, preparing, problem, add, remove, clear };
}

export function PhotoButton({ disabled, onChoose }: { disabled: boolean; onChoose: (files: File[]) => void }) {
  const input = useRef<HTMLInputElement>(null);
  return (
    <>
      <button
        type="button"
        onClick={() => input.current?.click()}
        disabled={disabled}
        aria-label="Add photos"
        title="Add photos"
        className="grid size-12 shrink-0 place-items-center rounded-2xl text-ocean enabled:hover:bg-mist disabled:opacity-50"
      >
        <Icon name="photo" />
      </button>
      <input
        ref={input}
        type="file"
        // iPhones turn their own format into JPEG when only these are asked for.
        accept="image/jpeg,image/png,image/webp"
        multiple
        hidden
        aria-label="Photos"
        onChange={({ currentTarget }) => {
          onChoose([...(currentTarget.files ?? [])]);
          currentTarget.value = ""; // so the same photo can be chosen again
        }}
      />
    </>
  );
}

type Props = {
  photos: string[];
  preparing: boolean;
  practice: boolean;
  company: string;
  agreed: boolean;
  onAgree: () => void;
  onRemove: (index: number) => void;
};

/** Shows exactly what will be sent, and asks for permission before the first time. */
export function PhotosToSend({ photos, preparing, practice, company, agreed, onAgree, onRemove }: Props) {
  const id = useId();
  const [saving, startSaving] = useTransition();
  const [notSaved, setNotSaved] = useState<string | null>(null);
  const agree = () =>
    startSaving(async () => {
      const result = await post("/chats/allow-photos");
      setNotSaved(result.ok ? null : result.message);
      if (result.ok) onAgree();
    });

  const pictures = (
    <ul className="flex flex-wrap gap-3 empty:hidden">
      {photos.map((photo, index) => (
        <li key={index} className="flex items-start gap-1">
          {/* eslint-disable-next-line @next/next/no-img-element -- made here a moment ago, so there is nothing to load */}
          <img
            src={photo}
            alt={`Photo ${index + 1}`}
            className="h-28 max-w-48 rounded-md border-2 border-evergreen/20 bg-white object-cover"
          />
          <button
            type="button"
            onClick={() => onRemove(index)}
            aria-label={`Remove photo ${index + 1}`}
            title="Remove"
            className="grid size-11 place-items-center rounded-md hover:bg-white"
          >
            <Icon name="close" />
          </button>
        </li>
      ))}
    </ul>
  );

  return (
    <section
      aria-labelledby={`${id}-title`}
      className="flex max-h-[60dvh] flex-col rounded-3xl border-2 border-slate/40 bg-mist p-4 text-lg"
    >
      <h2 id={`${id}-title`} className="sr-only">
        Photos to send
      </h2>
      {/* The words can scroll, but the button to agree always stays in sight. */}
      <div className="min-h-0 overflow-y-auto">
        {agreed && pictures}
        <p role="status">{preparing && "Getting your photo ready"}</p>
        {agreed ? (
          <p className="mt-2">
            {practice ? "Practice mode: photos stay in VIDYORA." : `Photos go to ${company} with your message.`} Don’t
            send people or private details.
          </p>
        ) : (
          <div>
            <p className="font-semibold">Before you send photos for the first time</p>
            <ul className="mt-1 list-disc space-y-1 pl-6">
              <li>
                With the real AI, your photos go to {company}, with your question. They go again with later messages in
                the same chat.
              </li>
              <li>Hidden details, such as where you took the photo, are removed first.</li>
              <li>VIDYORA keeps the photos until you delete the chat or turn off the AI.</li>
              <li>
                Send only study material. Don’t send people, names, marks, addresses, phone numbers or identity cards.
              </li>
            </ul>
            <div className="mt-3">{pictures}</div>
          </div>
        )}
      </div>
      {!agreed && (
        <div className="mt-3 shrink-0">
          <Button onClick={agree} disabled={saving}>
            {saving ? "Saving" : "I agree, use my photos"}
          </Button>
          <Notice>{notSaved}</Notice>
        </div>
      )}
    </section>
  );
}
