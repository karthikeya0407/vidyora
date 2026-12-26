"use client";

import { useState } from "react";
import { ChoiceGroup } from "@/components/ui/choice-group";
import { ListField, useList } from "@/components/ui/list-field";
import { TextField } from "@/components/ui/text-field";
import { KNOWLEDGE } from "../choices";
import type { Profile } from "../profile";
import { StepFrame } from "../step-frame";

export function GoalStep({ saved, editing }: { saved: Profile["goal"]; editing: boolean }) {
  const [undecided, setUndecided] = useState(saved.goal_undecided);
  const [goal, setGoal] = useState(saved.goal ?? "");
  const [reason, setReason] = useState(saved.goal_reason ?? "");
  const [knowledge, setKnowledge] = useState(saved.goal_knowledge);
  const others = useList(saved.other_goals);
  const interests = useList(saved.interests);
  const hasGoal = !undecided && goal.trim() !== "";

  const answers = () => ({
    goal: undecided ? null : goal,
    goal_undecided: undecided,
    goal_reason: hasGoal ? reason : null,
    goal_knowledge: hasGoal ? knowledge : null,
    other_goals: others.all(),
    interests: interests.all(),
  });

  return (
    <StepFrame step="goal" editing={editing} answers={answers}>
      {!undecided && (
        <TextField
          label="I want to become"
          hint="Any career, in your own words and your own language."
          value={goal}
          onChange={(event) => setGoal(event.target.value)}
          maxLength={100}
        />
      )}
      <label className="flex min-h-11 items-center gap-3 text-lg">
        <input
          type="checkbox"
          checked={undecided}
          onChange={(event) => setUndecided(event.target.checked)}
          className="size-6 accent-bright"
        />
        I’m not sure yet
      </label>
      {hasGoal && (
        <>
          <TextField
            label="What draws you to it?"
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            maxLength={300}
          />
          <ChoiceGroup
            legend="How much do you know about it already?"
            choices={KNOWLEDGE}
            value={knowledge}
            onChange={setKnowledge}
          />
        </>
      )}
      <ListField
        label={undecided ? "Careers you’re curious about" : "Other careers you’re considering"}
        hint="Leave this empty if nothing comes to mind."
        list={others}
      />
      <ListField
        label="Your interests"
        hint="For example: animals, cricket, drawing, fixing machines."
        list={interests}
      />
    </StepFrame>
  );
}
