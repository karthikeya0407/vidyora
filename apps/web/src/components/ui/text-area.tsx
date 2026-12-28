import { useId } from "react";

export function TextArea({
  label,
  hint,
  value,
  onChange,
  rows = 4,
  maxLength,
}: {
  label: string;
  hint?: string;
  value: string;
  onChange: (text: string) => void;
  rows?: number;
  maxLength: number;
}) {
  const id = useId();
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
      <textarea
        id={id}
        rows={rows}
        maxLength={maxLength}
        value={value}
        aria-describedby={hint && `${id}-hint`}
        onChange={(event) => onChange(event.target.value)}
        className="mt-2 block w-full rounded-lg border-2 border-slate bg-white p-3 text-lg leading-relaxed"
      />
    </div>
  );
}
