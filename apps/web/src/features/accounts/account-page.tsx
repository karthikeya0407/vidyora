import type { ReactNode } from "react";

const STEPS = ["Your details", "Your email", "Start"];

/** The heading and form area of an account page. `step` shows progress through registration. */
export function AccountPage({
  title,
  intro,
  step,
  children,
}: {
  title: string;
  intro?: ReactNode;
  step?: number;
  children?: ReactNode;
}) {
  return (
    <>
      {step !== undefined && (
        <ol className="mb-10 flex" aria-label="Creating your account">
          {STEPS.map((name, index) => (
            <li
              key={name}
              aria-current={index === step ? "step" : undefined}
              className={index < STEPS.length - 1 ? "flex-1" : ""}
            >
              <span className="flex items-center" aria-hidden="true">
                <span
                  className={`size-4 shrink-0 rounded-full border-2 border-bright ${index <= step ? "bg-bright" : ""}`}
                />
                {index < STEPS.length - 1 && (
                  <span
                    className={`flex-1 border-t-2 ${index < step ? "border-bright" : "border-dashed border-evergreen/50"}`}
                  />
                )}
              </span>
              <span className={`mt-2 block pr-3 ${index === step ? "font-semibold" : "text-evergreen/75"}`}>{name}</span>
            </li>
          ))}
        </ol>
      )}
      <h1 className="type-display text-4xl sm:text-5xl">{title}</h1>
      {intro && <p className="mt-4 text-lg text-evergreen/85">{intro}</p>}
      <div className="mt-8 space-y-6">{children}</div>
    </>
  );
}
