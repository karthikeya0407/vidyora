import type { ComponentProps } from "react";

const LOOKS = {
  primary: "bg-ocean text-white hover:bg-slate",
  quiet: "border-2 border-evergreen/50 text-evergreen hover:border-evergreen",
};

type Look = keyof typeof LOOKS;

export function buttonStyle(look: Look = "primary") {
  return `inline-flex min-h-12 items-center justify-center rounded-full px-7 text-lg font-semibold transition-colors disabled:opacity-60 ${LOOKS[look]}`;
}

export function Button({ look, className = "", ...props }: ComponentProps<"button"> & { look?: Look }) {
  return <button type="button" {...props} className={`${buttonStyle(look)} ${className}`} />;
}
