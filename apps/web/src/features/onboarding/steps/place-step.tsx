"use client";

import { useState } from "react";
import { SelectField } from "@/components/ui/select-field";
import { TextField } from "@/components/ui/text-field";
import { INDIAN_STATES } from "../choices";
import type { Profile } from "../profile";
import { StepFrame } from "../step-frame";

export function PlaceStep({
  saved,
  editing,
  countries,
}: {
  saved: Profile["place"];
  editing: boolean;
  countries: { value: string; label: string }[];
}) {
  const [country, setCountry] = useState(saved.country_code ?? "");
  const [region, setRegion] = useState(saved.region ?? "");
  const [city, setCity] = useState(saved.city ?? "");
  const inIndia = country === "IN";

  return (
    <StepFrame step="place" editing={editing} answers={() => ({ country_code: country || null, region, city })}>
      <SelectField
        label="Country"
        value={country}
        onChange={(value) => {
          setCountry(value);
          setRegion("");
          setCity("");
        }}
        options={countries}
        emptyLabel="Choose a country"
      />
      {country && (
        <>
          <TextField
            label={inIndia ? "State or union territory" : "State, province or region"}
            value={region}
            onChange={(event) => setRegion(event.target.value)}
            suggestions={inIndia ? INDIAN_STATES : undefined}
            maxLength={100}
            autoComplete="address-level1"
          />
          <TextField
            label="Town or city"
            hint="We never need your street address."
            value={city}
            onChange={(event) => setCity(event.target.value)}
            maxLength={100}
            autoComplete="address-level2"
          />
        </>
      )}
    </StepFrame>
  );
}
