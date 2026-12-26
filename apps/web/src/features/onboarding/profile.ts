export type EducationLevel =
  | "secondary"
  | "upper_secondary"
  | "vocational"
  | "undergraduate"
  | "postgraduate"
  | "doctorate"
  | "not_studying"
  | "other";
export type SkillLevel = "beginner" | "comfortable" | "confident";
export type LearningStyle = "videos" | "reading" | "practice" | "projects" | "discussion";
export type Knowledge = "new" | "some" | "a_lot";
export type Budget = "free_only" | "low_cost" | "flexible";
export type StudyTime = "morning" | "afternoon" | "evening" | "night" | "varies";

/** Must match ProfileOutput in apps/api/src/vidyora/modules/profiles/schemas.py */
export type Profile = {
  next_step: Step | null;
  place: { country_code: string | null; region: string | null; city: string | null };
  studies: {
    education_level: EducationLevel | null;
    education_detail: string | null;
    stream: string | null;
    subjects: string[];
  };
  goal: {
    goal: string | null;
    goal_undecided: boolean;
    goal_reason: string | null;
    goal_knowledge: Knowledge | null;
    other_goals: string[];
    interests: string[];
  };
  skills: { skills: { label: string; level: SkillLevel }[]; strengths: string[]; difficulties: string[] };
  learning: { language: string | null; learning_styles: LearningStyle[]; budget: Budget | null };
  time: { study_days: number[]; daily_minutes: number | null; study_time: StudyTime | null };
};

export type Step = "place" | "studies" | "goal" | "skills" | "learning" | "time";

/** The questions in order, with the reason for asking each one. */
export const STEPS: { id: Step; name: string; title: string; why: string }[] = [
  {
    id: "place",
    name: "Your place",
    title: "Where do you live?",
    why: "Courses, exams and scholarships are different in each place.",
  },
  {
    id: "studies",
    name: "Your studies",
    title: "What are you studying?",
    why: "Your roadmap should start from where you are now.",
  },
  {
    id: "goal",
    name: "Your goal",
    title: "What do you want to become?",
    why: "This is where your roadmap will lead. You can change it at any time.",
  },
  {
    id: "skills",
    name: "Your skills",
    title: "What can you already do?",
    why: "So you don’t spend time on things you already know.",
  },
  {
    id: "learning",
    name: "How you learn",
    title: "How do you like to learn?",
    why: "So the lessons we suggest suit you and your budget.",
  },
  {
    id: "time",
    name: "Your time",
    title: "When can you study?",
    why: "Your plan should fit the time you really have.",
  },
];
