const SHAPES = {
  side: "M4 6h24v20H4zM12 6v20",
  add: "M16 6v20M6 16h20",
  stop: "M8 8h16v16H8z",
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
