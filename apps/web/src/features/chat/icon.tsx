const SHAPES = {
  side: "M4 6h24v20H4zM12 6v20",
  add: "M16 6v20M6 16h20",
  stop: "M8 8h16v16H8z",
  photo: "M4 9h6l2.5-3h7L22 9h6v17H4zM16 12a5 5 0 1 0 0 10a5 5 0 1 0 0-10",
  close: "M10 10l12 12M22 10L10 22",
  send: "M16 26V7M8 14l8-8 8 8",
};

export function Icon({ name }: { name: keyof typeof SHAPES }) {
  return (
    <svg
      viewBox="0 0 32 32"
      aria-hidden="true"
      className="size-6 shrink-0"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={SHAPES[name]} />
    </svg>
  );
}
