"use client";

import { useState } from "react";
import { ChoiceGroup } from "@/components/ui/choice-group";
import { DAYS, MINUTES, STUDY_TIMES } from "../choices";
import type { Profile } from "../profile";
import { StepFrame } from "../step-frame";

export function TimeStep({ saved, editing }: { saved: Profile["time"]; editing: boolean }) {
  const [days, setDays] = useState(saved.study_days);
  const [minutes, setMinutes] = useState(saved.daily_minutes);
  const [time, setTime] = useState(saved.study_time);

  return (
    <StepFrame
      step="time"
      editing={editing}
      answers={() => ({ study_days: days, daily_minutes: minutes, study_time: time })}
    >
      <ChoiceGroup
        multiple
        legend="Which days can you study?"
        hint="Leave yourself some rest."
        choices={DAYS}
        value={days}
        onChange={setDays}
      />
      <ChoiceGroup legend="How long on each of those days?" choices={MINUTES} value={minutes} onChange={setMinutes} />
      <ChoiceGroup legend="What time suits you?" choices={STUDY_TIMES} value={time} onChange={setTime} />
    </StepFrame>
  );
}
