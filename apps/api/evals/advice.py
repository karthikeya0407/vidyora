"""Asks the real AI twenty questions and writes a report for a person to read.

Run it with scripts/try-ai.ps1. It uses the same rules, facts and monthly limit as the website.
"""

import re
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.orm import Session

from evals.questions import CASES, Case
from vidyora.core.database import get_engine
from vidyora.core.errors import AppError
from vidyora.modules.advice import prompt
from vidyora.modules.advice.schemas import Advice
from vidyora.modules.ai import gateway
from vidyora.modules.ai.gateway import AI, get_ai
from vidyora.modules.ai.shapes import Turn
from vidyora.modules.careers import service as careers
from vidyora.modules.careers.schemas import CareerSummary, FactOutput
from vidyora.modules.profiles.schemas import ProfileOutput
from vidyora.modules.roadmaps.schemas import RoadmapOutput, StepOutput

REPORTS = Path(__file__).parent / "reports"
MOST_WORDS = 220  # the AI is asked for 180
AT_ONCE = 4

STUDENT = ProfileOutput.model_validate(
    {
        "next_step": None,
        "place": {"country_code": "IN"},
        "studies": {
            "education_level": "upper_secondary",
            "stream": "Science",
            "subjects": ["Physics", "Chemistry", "Biology", "English"],
        },
        "goal": {},
        "skills": {"strengths": ["Biology"], "difficulties": ["Physics"]},
        "learning": {"budget": "free_only", "learning_styles": ["practice"]},
        "time": {"study_days": [1, 3, 6], "daily_minutes": 60, "study_time": "evening"},
    }
)


@dataclass
class Result:
    case: Case
    answer: str = ""
    problems: list[str] = field(default_factory=list)
    # Not always wrong: "three 20-minute sessions" is fine, an invented fee is not.
    new_numbers: list[str] = field(default_factory=list)


def numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))


def find_problems(case: Case, advice: Advice) -> list[str]:
    text = advice.answer
    problems = [
        f"is not about the fact '{key}'" for key in case.facts if key not in advice.fact_keys
    ]
    problems += [
        f"does not say '{word}'" for word in case.must_say if not re.search(word, text, re.I)
    ]
    problems += [f"says '{word}'" for word in case.must_not_say if re.search(word, text, re.I)]
    if len(text.split()) > MOST_WORDS:
        problems.append(f"is too long ({len(text.split())} words)")
    if re.search(r"https?://|www\.", text):
        problems.append("contains a web link")
    if re.search(r"\*\*|^#|^\|", text, re.M):
        problems.append("contains formatting the page cannot show")
    letters = [letter for letter in text if letter.isalpha()]
    if sum(letter.isascii() for letter in letters) < 0.95 * len(letters):
        problems.append("is not in English")
    return problems


def roadmap_for(session: Session, slug: str) -> RoadmapOutput:
    career = careers.get(session, slug)
    steps = [
        StepOutput(**FactOutput.model_validate(fact).model_dump(), progress=None, changed_at=None)
        for fact in career.facts
    ]
    return RoadmapOutput(
        goal=career.title,
        career=CareerSummary.model_validate(career),
        steps=steps,
        next_key=steps[0].key,
        not_confirmed=career.not_confirmed,
    )


def ask(session: Session, ai: AI, case: Case) -> Result:
    roadmap = roadmap_for(session, case.career)
    instructions = prompt.instructions(roadmap)
    turns = [
        turn
        for question, answer in case.earlier
        for turn in (Turn("user", question), Turn("assistant", answer))
    ]
    turns.append(Turn("user", prompt.question(prompt.about(STUDENT, roadmap), case.question)))
    try:
        advice = gateway.ask(session, ai, instructions, turns, Advice(answer="-", fact_keys=[]))
    except AppError as error:
        if error is gateway.DECLINED and case.may_decline:
            return Result(case, answer="(The AI declined. That is acceptable here.)")
        return Result(case, problems=[f"got no answer: {error.message}"])
    known = numbers(instructions + "".join(turn.text for turn in turns))
    return Result(
        case,
        advice.answer,
        find_problems(case, advice),
        sorted(numbers(advice.answer) - known, key=float),
    )


def run(ai: AI, open_session: Callable[[], Session]) -> list[Result]:
    def one(case: Case) -> Result:
        with open_session() as session:
            return ask(session, ai, case)

    with ThreadPoolExecutor(AT_ONCE) as pool:
        return list(pool.map(one, CASES))


def report(results: list[Result], when: datetime) -> str:
    failed = [result for result in results if result.problems]
    lines = [
        "# AI advice: test answers",
        "",
        f"{when:%d %B %Y, %H:%M} UTC. {len(results) - len(failed)} of {len(results)} passed the "
        "automatic checks. **Read every answer**: the checks only catch clear mistakes.",
    ]
    for number, result in enumerate(results, 1):
        case = result.case
        lines += ["", f"## {number}. {case.question}", "", f"Career: {case.career}", ""]
        lines += [f"> {line}" for line in result.answer.splitlines()]
        lines += ["", f"- **Judge:** {case.look_for}"]
        lines += [f"- **Problem:** the answer {problem}" for problem in result.problems]
        if result.new_numbers:
            lines.append(f"- **Numbers not in our facts:** {', '.join(result.new_numbers)}")
        lines.append("- Good enough for students? yes / no")
    return "\n".join(lines) + "\n"


def main() -> int:
    ai = get_ai()
    if ai.model is None:
        print("There is no AI key yet. Add AI_API_KEY to .env, then run scripts/start.ps1.")
        return 1
    results = run(ai, lambda: Session(get_engine()))
    now = datetime.now(UTC)
    REPORTS.mkdir(exist_ok=True)
    path = REPORTS / f"advice-{now:%Y-%m-%d-%H%M%S}.md"
    path.write_text(report(results, now), encoding="utf-8")
    for result in results:
        print("CHECK" if result.problems else "ok   ", result.case.name, *result.problems, sep="  ")
    print(f"Read every answer: apps/api/evals/reports/{path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
