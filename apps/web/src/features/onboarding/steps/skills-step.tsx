"use client";

import { useState } from "react";
import { ListField, useList } from "@/components/ui/list-field";
import { SKILL_LEVELS } from "../choices";
import type { Profile, SkillLevel } from "../profile";
import { StepFrame } from "../step-frame";

export function SkillsStep({ saved, editing }: { saved: Profile["skills"]; editing: boolean }) {
  const skills = useList(saved.skills.map((skill) => skill.label));
  const [levels, setLevels] = useState<Record<string, SkillLevel>>(() =>
    Object.fromEntries(saved.skills.map((skill) => [skill.label, skill.level])),
  );
  const strengths = useList(saved.strengths);
  const difficulties = useList(saved.difficulties);

  const answers = () => ({
    skills: skills.all().map((label) => ({ label, level: levels[label] ?? "beginner" })),
    strengths: strengths.all(),
    difficulties: difficulties.all(),
  });

  return (
    <StepFrame step="skills" editing={editing} answers={answers}>
      <ListField
        label="Your skills"
        hint="Anything counts. For example: cooking, Excel, public speaking."
        list={skills}
        renderExtra={(skill) => (
          <select
            aria-label={`How good are you at ${skill}?`}
            value={levels[skill] ?? "beginner"}
            onChange={(event) => setLevels({ ...levels, [skill]: event.target.value as SkillLevel })}
            className="h-9 rounded-md bg-evergreen px-2 text-base"
          >
            {SKILL_LEVELS.map(({ value, label }) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        )}
      />
      <ListField
        label="Things that come easily to you"
        hint="For example: explaining things, remembering facts, working with people."
        list={strengths}
      />
      <ListField
        label="Things you find hard"
        hint="For example: algebra, exams, staying focused. Other students can’t see this."
        list={difficulties}
      />
    </StepFrame>
  );
}
