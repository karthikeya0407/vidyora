"use client";

import { useState } from "react";
import { ChoiceGroup } from "@/components/ui/choice-group";
import { ListField, useList } from "@/components/ui/list-field";
import { TextField } from "@/components/ui/text-field";
import { DETAIL_QUESTION, educationLevels, hasStream } from "../choices";
import type { Profile } from "../profile";
import { StepFrame } from "../step-frame";

export function StudiesStep({
  saved,
  editing,
  country,
}: {
  saved: Profile["studies"];
  editing: boolean;
  country: string | null;
}) {
  const [level, setLevel] = useState(saved.education_level);
  const [detail, setDetail] = useState(saved.education_detail ?? "");
  const [stream, setStream] = useState(saved.stream ?? "");
  const subjects = useList(saved.subjects);

  const answers = () => ({
    education_level: level,
    education_detail: level ? detail : null,
    stream: hasStream(level) ? stream : null,
    subjects: subjects.all(),
  });

  return (
    <StepFrame step="studies" editing={editing} answers={answers}>
      <ChoiceGroup legend="Your current level" choices={educationLevels(country)} value={level} onChange={setLevel} />
      {level && (
        <TextField
          label={DETAIL_QUESTION[level]}
          value={detail}
          onChange={(event) => setDetail(event.target.value)}
          maxLength={100}
        />
      )}
      {hasStream(level) && (
        <TextField
          label="Your stream or main field"
          hint="For example: Commerce, Science, Arts or Nursing."
          value={stream}
          onChange={(event) => setStream(event.target.value)}
          maxLength={100}
        />
      )}
      {level && level !== "not_studying" && (
        <ListField label="Your subjects" hint="Add them one at a time, or put commas between them." list={subjects} />
      )}
    </StepFrame>
  );
}
