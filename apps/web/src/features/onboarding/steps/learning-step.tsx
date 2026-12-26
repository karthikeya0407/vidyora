"use client";

import { useState } from "react";
import { ChoiceGroup } from "@/components/ui/choice-group";
import { TextField } from "@/components/ui/text-field";
import { BUDGETS, LANGUAGES, LEARNING_STYLES } from "../choices";
import type { Profile } from "../profile";
import { StepFrame } from "../step-frame";

export function LearningStep({ saved, editing }: { saved: Profile["learning"]; editing: boolean }) {
  const [language, setLanguage] = useState(saved.language ?? "");
  const [styles, setStyles] = useState(saved.learning_styles);
  const [budget, setBudget] = useState(saved.budget);

  return (
    <StepFrame step="learning" editing={editing} answers={() => ({ language, learning_styles: styles, budget })}>
      <TextField
        label="Language you learn best in"
        value={language}
        onChange={(event) => setLanguage(event.target.value)}
        suggestions={LANGUAGES}
        maxLength={100}
      />
      <ChoiceGroup
        multiple
        legend="What helps you learn?"
        hint="Choose as many as you like."
        choices={LEARNING_STYLES}
        value={styles}
        onChange={setStyles}
      />
      <ChoiceGroup legend="Can you pay for learning?" choices={BUDGETS} value={budget} onChange={setBudget} />
    </StepFrame>
  );
}
