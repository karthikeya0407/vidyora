import type { Budget, EducationLevel, Knowledge, LearningStyle, SkillLevel, StudyTime } from "./profile";

type Choice<T> = { value: T; label: string };

const EVERYWHERE: Record<EducationLevel, string> = {
  secondary: "Lower secondary school",
  upper_secondary: "Upper secondary or high school",
  vocational: "Vocational or technical course",
  undergraduate: "Bachelor’s degree",
  postgraduate: "Master’s degree",
  doctorate: "Doctorate",
  not_studying: "Not studying right now",
  other: "Something else",
};

/** Familiar names for each country. To support another country well, add it here. */
const BY_COUNTRY: Record<string, Partial<Record<EducationLevel, string>>> = {
  IN: {
    secondary: "Class 10 or below",
    upper_secondary: "Class 11 or 12 (Intermediate)",
    vocational: "ITI, diploma or vocational course",
    doctorate: "PhD",
  },
};

export function educationLevels(country: string | null): Choice<EducationLevel>[] {
  const names = { ...EVERYWHERE, ...(country ? BY_COUNTRY[country] : undefined) };
  return Object.entries(names).map(([value, label]) => ({ value: value as EducationLevel, label }));
}

export const DETAIL_QUESTION: Record<EducationLevel, string> = {
  secondary: "Which class or grade are you in?",
  upper_secondary: "Which class or grade are you in?",
  vocational: "Which course, and which year?",
  undergraduate: "Which degree, and which year or semester?",
  postgraduate: "Which degree, and which year or semester?",
  doctorate: "What is your research about?",
  not_studying: "What is the highest qualification you have finished?",
  other: "What are you studying?",
};

/** Younger classes usually have no stream, and researchers have already described their field. */
export const hasStream = (level: EducationLevel | null) =>
  level !== null && level !== "secondary" && level !== "doctorate";

export const KNOWLEDGE: Choice<Knowledge>[] = [
  { value: "new", label: "I’m new to it" },
  { value: "some", label: "I know some of it" },
  { value: "a_lot", label: "I know a lot" },
];

export const SKILL_LEVELS: Choice<SkillLevel>[] = [
  { value: "beginner", label: "Beginner" },
  { value: "comfortable", label: "Comfortable" },
  { value: "confident", label: "Confident" },
];

export const LEARNING_STYLES: Choice<LearningStyle>[] = [
  { value: "videos", label: "Watching videos" },
  { value: "reading", label: "Reading" },
  { value: "practice", label: "Practice questions" },
  { value: "projects", label: "Making things" },
  { value: "discussion", label: "Talking it through" },
];

export const BUDGETS: Choice<Budget>[] = [
  { value: "free_only", label: "Only free resources" },
  { value: "low_cost", label: "A little, if it’s worth it" },
  { value: "flexible", label: "Cost is not a problem" },
];

export const DAYS: Choice<number>[] = [
  { value: 1, label: "Monday" },
  { value: 2, label: "Tuesday" },
  { value: 3, label: "Wednesday" },
  { value: 4, label: "Thursday" },
  { value: 5, label: "Friday" },
  { value: 6, label: "Saturday" },
  { value: 7, label: "Sunday" },
];

export const MINUTES: Choice<number>[] = [
  { value: 15, label: "15 minutes" },
  { value: 30, label: "30 minutes" },
  { value: 60, label: "1 hour" },
  { value: 120, label: "2 hours" },
  { value: 180, label: "3 hours" },
  { value: 240, label: "4 hours" },
  { value: 360, label: "6 hours" },
];

export const STUDY_TIMES: Choice<StudyTime>[] = [
  { value: "morning", label: "Morning" },
  { value: "afternoon", label: "Afternoon" },
  { value: "evening", label: "Evening" },
  { value: "night", label: "Night" },
  { value: "varies", label: "It changes" },
];

export const LANGUAGES = [
  "English", "Telugu", "Hindi", "Assamese", "Bengali", "Gujarati", "Kannada", "Malayalam", "Marathi", "Odia",
  "Punjabi", "Tamil", "Urdu", "Arabic", "Chinese", "French", "German", "Indonesian", "Japanese", "Korean",
  "Portuguese", "Russian", "Spanish", "Swahili", "Turkish", "Vietnamese",
];

export const INDIAN_STATES = [
  "Andaman and Nicobar Islands", "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chandigarh",
  "Chhattisgarh", "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Goa", "Gujarat", "Haryana",
  "Himachal Pradesh", "Jammu and Kashmir", "Jharkhand", "Karnataka", "Kerala", "Ladakh", "Lakshadweep",
  "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Puducherry",
  "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand",
  "West Bengal",
];

export const labelOf = <T>(choices: Choice<T>[], value: T | null) =>
  choices.find((choice) => choice.value === value)?.label ?? null;
