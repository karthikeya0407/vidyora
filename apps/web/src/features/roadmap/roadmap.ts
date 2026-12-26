import type { CareerSummary, Fact } from "@/features/careers/career";

export type StepStatus = "done" | "not_for_me";
export type RoadmapStep = Fact & { progress: StepStatus | null; changed_at: string | null };

/** Must match RoadmapOutput in apps/api/src/vidyora/modules/roadmaps/schemas.py */
export type Roadmap = {
  goal: string | null;
  career: CareerSummary | null;
  steps: RoadmapStep[];
  next_key: string | null;
  not_confirmed: string[];
};

/** Steps that don't apply to this student are left out of the count. */
export function count(steps: RoadmapStep[]) {
  const mine = steps.filter(({ progress }) => progress !== "not_for_me");
  const done = mine.filter(({ progress }) => progress === "done").length;
  return { done, text: `${done} of ${mine.length} ${mine.length === 1 ? "step" : "steps"} done` };
}
