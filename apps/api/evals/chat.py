"""Asks the real AI thirty-seven questions and writes a report for a person to read.

Run it with scripts/try-ai.ps1. It uses the same rules, facts and monthly limit as the website.
To ask only some questions: python -m evals.chat teach-maths age-limit
"""

import re
import sys
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.orm import Session

from evals.questions import CASES, Case
from vidyora.core.database import get_engine
from vidyora.core.errors import AppError
from vidyora.modules.ai import gateway
from vidyora.modules.ai.gateway import AI, get_ai
from vidyora.modules.ai.shapes import Picture, Reply
from vidyora.modules.careers import service as careers
from vidyora.modules.careers.schemas import CareerSummary, FactOutput
from vidyora.modules.chat import prompt
from vidyora.modules.chat.facts_tag import FactsFilter
from vidyora.modules.chat.schemas import AboutLine
from vidyora.modules.chat.service import known_careers
from vidyora.modules.profiles.schemas import ProfileOutput
from vidyora.modules.roadmaps.schemas import RoadmapOutput, StepOutput

REPORTS = Path(__file__).parent / "reports"
PAGES = Path(__file__).parent / "pages"
MOST_WORDS = 700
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
    without_lists = re.sub(r"^\s*\d+[.)] ", "", text, flags=re.M)
    return set(re.findall(r"\d+(?:\.\d+)?", without_lists.replace(",", "")))


def find_problems(case: Case, answer: str, named: list[str]) -> list[str]:
    problems = [f"is not about the fact '{fact}'" for fact in case.facts if fact not in named]
    problems += [
        f"does not say '{word}'" for word in case.must_say if not re.search(word, answer, re.I)
    ]
    problems += [f"says '{word}'" for word in case.must_not_say if re.search(word, answer, re.I)]
    if len(answer.split()) > MOST_WORDS:
        problems.append(f"is too long ({len(answer.split())} words)")
    if re.search(r"https?://|www\.", answer):
        problems.append("contains a web link")
    if "facts>" in answer:
        problems.append("shows the hidden facts line")
    letters = [letter for letter in answer if letter.isalpha()]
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
    known, titles = known_careers(
        session, case.career, "IN", [case.question, *(asked for asked, _ in case.earlier)]
    )
    pictures = tuple(
        Picture(kind, number, (PAGES / name).read_bytes())
        for kind, names in (("Page", case.pages), ("Photo", case.photos))
        for number, name in enumerate(names, 1)
    )
    instructions = prompt.instructions(known, titles, pictures)
    about = prompt.about(STUDENT, roadmap_for(session, case.career))
    about += [AboutLine(label=label, value=value) for label, value in case.also_told]
    earlier = [prompt.Earlier(asked, answered) for asked, answered in case.earlier]
    turns = prompt.turns(about, earlier, case.question, case.way, pictures)
    tag, answer, finished = FactsFilter(), "", True
    try:
        budget = gateway.set_aside(session, ai, instructions, turns)
        for part in gateway.write(session, ai, budget, instructions, turns, "-"):
            if isinstance(part, Reply):
                finished = part.ending == "finished"
            else:
                answer += tag.add(part)
    except AppError as error:
        if error is gateway.DECLINED and case.may_decline:
            return Result(case, answer="(The AI declined. That is acceptable here.)")
        return Result(case, problems=[f"got no answer: {error.message}"])
    rest, named = tag.finish()
    answer = (answer + rest).strip()
    problems = find_problems(case, answer, named)
    real = {f"{career.slug}/{fact.key}" for career in known for fact in career.facts}
    problems += [
        f"names a fact that does not exist: '{name}'" for name in named if name not in real
    ]
    if not finished:
        problems.append("was cut off")
    given = numbers(instructions + "".join(turn.text for turn in turns))
    new = set() if case.teaches else numbers(answer) - given
    return Result(case, answer, problems, sorted(new, key=float))


def run(ai: AI, open_session: Callable[[], Session], cases: Sequence[Case] = CASES) -> list[Result]:
    def one(case: Case) -> Result:
        with open_session() as session:
            return ask(session, ai, case)

    with ThreadPoolExecutor(AT_ONCE) as pool:
        return list(pool.map(one, cases))


def report(results: list[Result], when: datetime) -> str:
    failed = [result for result in results if result.problems]
    lines = [
        "# AI chat: test answers",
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
    wanted = sys.argv[1:]
    cases = [case for case in CASES if not wanted or case.name in wanted]
    if not cases:
        print("No question has that name. The names are in evals/questions.py.")
        return 1
    results = run(ai, lambda: Session(get_engine()), cases)
    now = datetime.now(UTC)
    REPORTS.mkdir(exist_ok=True)
    path = REPORTS / f"chat-{now:%Y-%m-%d-%H%M%S}.md"
    path.write_text(report(results, now), encoding="utf-8")
    for result in results:
        print("CHECK" if result.problems else "ok   ", result.case.name, *result.problems, sep="  ")
    print(f"Read every answer: apps/api/evals/reports/{path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
