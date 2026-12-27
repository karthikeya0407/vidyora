/** Must match Guide in apps/api/src/vidyora/modules/admissions/schemas.py */
export type Guide = {
  id: string;
  title: string;
  run_by: string;
  full_name: string;
  gives: string;
  based_on: string;
  exams: string[];
  careers: string[];
  steps: string[];
  choices: { name: string; meaning: string }[];
  fees: { what: string; amounts: { who: string; rupees: number }[]; back: string }[];
  lose: string[];
  documents: string[];
  year: number;
  dates: { what: string; starts_on: string; ends_on: string | null }[];
  note: string | null;
  unknown: string[];
  website: string;
  sources: { title: string; url: string }[];
  checked_on: string;
};

export type Admissions = { goal: string | null; career: string | null; guides: Guide[] };

/** The guides for the student's goal come first, in their own group. */
export function grouped({ goal, career, guides }: Admissions) {
  const forGoal = guides.filter(({ careers }) => career !== null && careers.includes(career));
  if (!forGoal.length) return [{ id: "all", title: "All guides", guides }];
  const others = guides.filter((guide) => !forGoal.includes(guide));
  return [
    { id: "goal", title: `For your goal: ${goal}`, guides: forGoal },
    { id: "others", title: "Other guides", guides: others },
  ].filter((group) => group.guides.length > 0);
}

export const rupees = (amount: number) => (amount ? `₹${amount.toLocaleString("en-IN")}` : "Free");
