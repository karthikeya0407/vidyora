import { useId } from "react";

export function SelectField({
  label,
  value,
  onChange,
  name,
  defaultValue,
  options,
  emptyLabel,
}: {
  label: string;
  value?: string;
  onChange?: (value: string) => void;
  name?: string;
  defaultValue?: string;
  options: { value: string; label: string }[];
  emptyLabel: string;
}) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="block text-lg font-semibold">
        {label}
      </label>
      <select
        id={id}
        name={name}
        defaultValue={defaultValue}
        value={value}
        onChange={onChange && ((event) => onChange(event.target.value))}
        className="mt-2 h-13 w-full rounded-lg border-2 border-slate bg-white px-4 text-lg"
      >
        <option value="">{emptyLabel}</option>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </div>
  );
}
