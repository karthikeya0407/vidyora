/**
 * The only place the VIDYORA logo is drawn, so it can never be distorted elsewhere.
 *
 * WAITING FOR ARTWORK: until the original file is in public/brand/, this shows the
 * name as ordinary text. It is not a substitute logo.
 */
export function BrandLogo() {
  return <span className="text-xl font-semibold">VIDYORA</span>;
}
