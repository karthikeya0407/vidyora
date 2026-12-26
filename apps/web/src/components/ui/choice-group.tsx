"use client";

import { useId } from "react";

type Choice<T> = { value: T; label: string };

type Common<T> = { legend: string; hint?: string; choices: readonly Choice<T>[] };
type One<T> = Common<T> & { multiple?: false; value: T | null; onChange: (value: T | null) => void };
type Many<T> = Common<T> & { multiple: true; value: readonly T[]; onChange: (value: T[]) => void };

/** Large tappable choices. In single mode, tapping the chosen answer again clears it. */
export function ChoiceGroup<T extends string | number>(props: One<T> | Many<T>) {
  const id = useId();
  const isChosen = (value: T) => (props.multiple ? props.value.includes(value) : props.value === value);

  function toggle(value: T) {
    if (!props.multiple) props.onChange(props.value === value ? null : value);
    else if (isChosen(value)) props.onChange(props.value.filter((other) => other !== value));
    else props.onChange([...props.value, value]);
  }

  return (
    <fieldset aria-describedby={props.hint ? `${id}-hint` : undefined}>
      <legend className="text-lg font-semibold">{props.legend}</legend>
      {props.hint && (
        <p id={`${id}-hint`} className="text-evergreen/75">
          {props.hint}
        </p>
      )}
      <div className="mt-3 flex flex-wrap gap-3">
        {props.choices.map(({ value, label }) => (
          <button
            key={value}
            type="button"
            aria-pressed={isChosen(value)}
            onClick={() => toggle(value)}
            className={`min-h-11 rounded-full border-2 px-5 text-lg ${
              isChosen(value) ? "border-bright bg-bright font-semibold text-evergreen" : "border-evergreen/50 hover:border-evergreen"
            }`}
          >
            {isChosen(value) && <span aria-hidden="true">✓ </span>}
            {label}
          </button>
        ))}
      </div>
    </fieldset>
  );
}
