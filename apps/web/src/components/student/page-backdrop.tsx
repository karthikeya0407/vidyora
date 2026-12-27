import { useId } from "react";

/**
 * Wide, still waves of soft colour behind the pages. They stay pale, because some words stand right
 * on them, and they have no lines that could run through a word.
 */
export function PageBackdrop({ className = "" }: { className?: string }) {
  // Next.js keeps the previous page in the document, and two gradients may not share a name.
  const id = useId();
  return (
    <svg
      viewBox="0 0 1200 800"
      preserveAspectRatio="none"
      aria-hidden="true"
      className={`pointer-events-none fixed inset-0 -z-10 size-full ${className}`}
    >
      <defs>
        <linearGradient id={`${id}sky`} x1="0" y1="0" x2="1" y2="1">
          <stop stopColor="#fff" />
          <stop offset="1" stopColor="var(--color-bright)" stopOpacity="0.14" />
        </linearGradient>
        <linearGradient id={`${id}teal`} x1="0" y1="0" x2="1" y2="0">
          <stop stopColor="var(--color-bright)" stopOpacity="0.08" />
          <stop offset="1" stopColor="var(--color-bright)" stopOpacity="0.24" />
        </linearGradient>
        <linearGradient id={`${id}olive`} x1="0" y1="0" x2="1" y2="0">
          <stop stopColor="var(--color-olive)" stopOpacity="0.3" />
          <stop offset="1" stopColor="var(--color-olive)" stopOpacity="0.12" />
        </linearGradient>
        <linearGradient id={`${id}ocean`} x1="0" y1="0" x2="1" y2="0">
          <stop stopColor="var(--color-ocean)" stopOpacity="0.12" />
          <stop offset="1" stopColor="var(--color-ocean)" stopOpacity="0.26" />
        </linearGradient>
      </defs>
      <rect width="1200" height="800" fill="#fff" />
      <rect width="1200" height="800" fill={`url(#${id}sky)`} />
      <path d="M560 0 C 700 130 860 60 980 170 S 1090 380 1200 400 V 0 Z" fill={`url(#${id}teal)`} />
      <path d="M860 0 C 940 90 1040 50 1100 130 S 1150 230 1200 240 V 0 Z" fill={`url(#${id}ocean)`} />
      <path d="M0 330 C 160 300 260 430 470 450 S 850 420 1200 610 V 800 H 0 Z" fill={`url(#${id}teal)`} />
      <path d="M0 520 C 180 470 330 640 560 640 S 930 560 1200 700 V 800 H 0 Z" fill={`url(#${id}olive)`} />
      <path d="M0 700 C 220 640 400 770 660 750 S 1010 640 1200 660 V 800 H 0 Z" fill={`url(#${id}ocean)`} />
    </svg>
  );
}
