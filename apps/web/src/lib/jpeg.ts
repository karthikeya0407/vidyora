/** Sharp enough for the AI to read a full page, for about half a cent. */
export const LONG_SIDE = 1792;
// Must stay below LARGEST_PICTURE in apps/api/src/vidyora/modules/chat/schemas.py. Base64 is a third longer.
const LONGEST_TEXT = (2 * 1024 * 1024 * 4) / 3;

/** A "data:" address with the picture inside. It holds only what can be seen, no hidden details. */
export function toJpeg(canvas: HTMLCanvasElement): string {
  for (const quality of [0.85, 0.6, 0.3]) {
    const picture = canvas.toDataURL("image/jpeg", quality);
    if (picture.startsWith("data:image/jpeg") && picture.length < LONGEST_TEXT) return picture;
  }
  throw new Error("This picture cannot be sent");
}

/** Only the picture itself, as the backend wants it. */
export const base64 = (picture: string) => picture.slice(picture.indexOf(",") + 1);
