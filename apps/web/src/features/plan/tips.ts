/** Our own words. One for each day of the week, beginning with Sunday. */
const TIPS = [
  "Look back at the week. What went well, and what will you try differently?",
  "Close the book and write down what you remember. Then check what you missed.",
  "Explain today’s topic aloud, as if you were teaching a friend.",
  "Do the hardest task first, while your mind is fresh.",
  "Go over yesterday’s topic for five minutes before you start a new one.",
  "Put your phone in another room until the task is finished.",
  "Got a question wrong? Write down why. That is where you learn the most.",
];

/** The day is written like 2026-12-27. */
export const tipFor = (day: string) => TIPS[new Date(`${day}T00:00:00Z`).getUTCDay()];
