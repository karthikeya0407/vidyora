import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { clock, toStudyAgain, type PracticeTest, type Question } from "./practice";
import { RunningTest } from "./running-test";

const refresh = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ refresh }) }));

const question = (id: string, topic: string, chosen: number | null = null): Question => ({
  id,
  part: 0,
  passage: null,
  topic,
  question: `Question ${id}?`,
  options: ["one", "two", "three", "four"],
  chosen,
  answer: null,
  why: null,
  source: null,
});
const running: PracticeTest = {
  id: "t",
  subject: "Maths",
  finished: false,
  seconds_left: 62,
  right: null,
  parts: [],
  part: 0,
  marks: null,
  out_of: null,
  questions: [question("a", "Ratios"), question("b", "Speed")],
};

const answer = (status = 204) =>
  new Response(status === 204 ? null : JSON.stringify({ code: "x", message: "It did not work." }), { status });

beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => answer()),
  );
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  refresh.mockClear();
});

const calls = () => vi.mocked(fetch).mock.calls.map(([address]) => String(address));
const pass = (seconds: number) => act(() => vi.advanceTimersByTimeAsync(seconds * 1000));

test("the clock is easy to read", () => {
  expect([600, 65, 9, 0].map(clock)).toEqual(["10:00", "1:05", "0:09", "0:00"]);
});

test("the three topics with the most mistakes are studied first", () => {
  const done = [
    { ...question("a", "Ratios", 1), answer: 1 },
    { ...question("b", "Speed", 0), answer: 1 },
    { ...question("c", "Speed"), answer: 1 },
  ];
  expect(toStudyAgain(done)).toEqual(["Speed"]);
  const more = ["Grammar", "Spelling", "Reading"].map((topic) => ({ ...question(topic, topic), answer: 1 }));
  const half = { ...question("d", "Ratios"), answer: 1 };
  expect(toStudyAgain([...done, half, ...more])).toEqual(["Speed", "Grammar", "Spelling"]);
});

test("the test finishes by itself when the time is over, only once", async () => {
  render(<RunningTest test={running} />);
  await pass(3);
  expect(screen.getByText("One minute left")).toBeTruthy();
  expect(calls()).toEqual([]);
  await pass(70);
  expect(calls()).toEqual(["/api/practice/tests/t/finish"]);
  expect(refresh).toHaveBeenCalledTimes(1);
});

test("an answer that could not be saved is taken back", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(answer(500));
  render(<RunningTest test={running} />);
  const choice = screen.getAllByRole<HTMLInputElement>("radio", { name: "two" })[0];
  fireEvent.click(choice);
  expect(choice.checked).toBe(true);
  await pass(1);
  expect(choice.checked).toBe(false);
  expect(screen.getByRole("alert").textContent).toContain("It did not work.");
});

test("finishing asks first if questions are empty, and waits for answers still being saved", async () => {
  let save: (response: Response) => void = () => {};
  vi.mocked(fetch).mockReturnValueOnce(new Promise<Response>((resolve) => (save = resolve)));
  render(<RunningTest test={running} />);
  fireEvent.click(screen.getAllByRole("radio", { name: "two" })[0]);
  await pass(0);
  fireEvent.click(screen.getByRole("button", { name: "Finish" }));
  expect(screen.getByText("1 question has no answer.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Finish anyway" }));
  await pass(1);
  expect(calls()).toEqual(["/api/practice/tests/t/answer"]);
  save(answer());
  await pass(1);
  expect(calls()).toEqual(["/api/practice/tests/t/answer", "/api/practice/tests/t/finish"]);
});

const part = (name: string) => ({ name, questions: 2, out_of: 2, right: null, wrong: null, marks: null });
const exam: PracticeTest = { ...running, parts: [part("English"), part("Maths")], out_of: 4 };

test("an exam goes to the next part, and only the last part finishes it", async () => {
  const { rerender } = render(<RunningTest key="0" test={exam} />);
  expect(screen.getByRole("heading", { name: "Part 1 of 2: English" })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Next part" }));
  expect(screen.getByRole("alert").textContent).toContain("You can’t come back to this part.");
  fireEvent.click(screen.getByRole("button", { name: "Next part anyway" }));
  await pass(1);
  expect(vi.mocked(fetch).mock.calls.map(([to, { body } = {}]) => [to, body])).toEqual([
    ["/api/practice/tests/t/next", JSON.stringify({ part: 0 })],
  ]);
  rerender(<RunningTest key="1" test={{ ...exam, part: 1 }} />);
  expect(document.activeElement?.textContent).toBe("Part 2 of 2: Maths");
  expect(screen.getByRole("button", { name: "Finish" })).toBeTruthy();
});

test("keep going takes the student to the first empty question", () => {
  render(<RunningTest test={running} />);
  fireEvent.click(screen.getAllByRole("radio", { name: "two" })[0]);
  fireEvent.click(screen.getByRole("button", { name: "Finish" }));
  fireEvent.click(screen.getByRole("button", { name: "Keep going" }));
  expect((document.activeElement as HTMLInputElement).name).toBe("b");
});
