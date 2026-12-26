"use client";

import { useId, useState, type ComponentProps } from "react";

type Props = Omit<ComponentProps<"input">, "id"> & { label: string; hint?: string; error?: string; suggestions?: string[] };

export function TextField({ label, hint, error, suggestions, type = "text", ...props }: Props) {
  const id = useId();
  const [shown, setShown] = useState(false);
  const isPassword = type === "password";
  const described = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(" ");

  return (
    <div>
      <label htmlFor={id} className="block text-lg font-semibold">
        {label}
      </label>
      {hint && (
        <p id={`${id}-hint`} className="text-evergreen/75">
          {hint}
        </p>
      )}
      <div className="relative mt-2">
        <input
          {...props}
          id={id}
          type={isPassword && shown ? "text" : type}
          list={suggestions && `${id}-suggestions`}
          aria-invalid={error ? true : undefined}
          aria-describedby={described || undefined}
          className={`h-13 w-full rounded-lg border-2 bg-white px-4 text-lg ${isPassword ? "pr-20" : ""} ${
            error ? "border-dashed border-evergreen" : "border-slate"
          }`}
        />
        {suggestions && (
          <datalist id={`${id}-suggestions`}>
            {suggestions.map((suggestion) => (
              <option key={suggestion} value={suggestion} />
            ))}
          </datalist>
        )}
        {isPassword && (
          <button
            type="button"
            onClick={() => setShown(!shown)}
            aria-label={`${shown ? "Hide" : "Show"} ${label.toLowerCase()}`}
            className="absolute inset-y-0 right-0 px-4 font-semibold"
          >
            {shown ? "Hide" : "Show"}
          </button>
        )}
      </div>
      {error && (
        <p id={`${id}-error`} className="mt-2">
          <strong aria-hidden="true">! </strong>
          {error}
        </p>
      )}
    </div>
  );
}
