import { expect, test } from "vitest";
import { readChoices, toQuery } from "./resource";

const careers = ["doctor", "cook"];

test("the student's goal is used until they choose something else", () => {
  expect(readChoices({}, careers, "cook").career).toBe("cook");
  expect(readChoices({ career: "" }, careers, "cook").career).toBe("");
  expect(readChoices({ career: "doctor" }, careers, "cook").career).toBe("doctor");
  expect(readChoices({}, careers, null).career).toBe("");
});

test("anything we don't offer in the address is ignored", () => {
  const choices = readChoices({ q: ["a", "b"], kind: "toString", career: "../x", saved: "1" }, careers, "cook");
  expect(choices).toEqual({ q: "", kind: "", career: "", saved: false });
  expect(toQuery(choices)).toBe("");
});

test("only what was chosen is sent to the backend", () => {
  const choices = readChoices({ q: "  mock & test ", kind: "practice", career: "doctor", saved: "yes" }, careers, null);
  expect(toQuery(choices)).toBe("q=mock+%26+test&kind=practice&career=doctor&saved=true");
});
