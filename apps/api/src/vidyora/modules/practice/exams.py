"""Real exams that students can practise in full length.

Every number comes from the official notice named here. A test keeps a copy of its parts, so
a new year's rules can be entered without changing tests that are already taken. Never remove
an exam or change its id: old tests refer to it.
"""

from fractions import Fraction

from pydantic import BaseModel, HttpUrl

# In all these exams a wrong answer loses a quarter of the marks of its question.
PENALTY = Fraction(1, 4)


class Part(BaseModel):
    name: str
    subject: str
    questions: int
    marks: int
    minutes: int


class Exam(BaseModel):
    id: str
    name: str
    about: str
    career: str
    notice: str
    url: HttpUrl
    pass_rule: str
    parts: list[Part]


BANK_RULE = (
    "In the real exam you must reach a minimum mark in every part. IBPS sets it for each exam."
)
SSC_RULE = "In the real exam the marks you need change every year. SSC announces them later."


def _ssc(*order: str) -> list[Part]:
    names = {
        "reasoning": "Reasoning",
        "awareness": "General awareness",
        "maths": "Maths",
        "english": "English",
    }
    return [
        Part(name=names[subject], subject=subject, questions=25, marks=50, minutes=15)
        for subject in order
    ]


EXAMS = {
    exam.id: exam
    for exam in [
        Exam(
            id="ibps-officer",
            name="Bank officer, first exam",
            about="IBPS PO preliminary exam",
            career="bank-officer",
            notice="IBPS officer notice, 2026",
            url=HttpUrl(
                "https://www.ibps.in/wp-content/uploads/"
                "Detailed-Notification_CRP-PO-XVI_Final_V1_30.06.2026.pdf"
            ),
            pass_rule=BANK_RULE,
            parts=[
                Part(name="English", subject="english", questions=30, marks=30, minutes=20),
                Part(name="Maths", subject="maths", questions=35, marks=30, minutes=20),
                Part(name="Reasoning", subject="reasoning", questions=35, marks=40, minutes=20),
            ],
        ),
        Exam(
            id="ibps-clerk",
            name="Bank clerk, first exam",
            about="IBPS CSA preliminary exam",
            career="bank-clerk",
            notice="IBPS clerk notice, 2026",
            url=HttpUrl(
                "https://www.ibps.in/wp-content/uploads/Notification_CRP_CSA_XVI-Final.pdf"
            ),
            pass_rule=BANK_RULE,
            parts=[
                Part(name="English", subject="english", questions=30, marks=30, minutes=20),
                Part(name="Maths", subject="maths", questions=35, marks=35, minutes=20),
                Part(name="Reasoning", subject="reasoning", questions=35, marks=35, minutes=20),
            ],
        ),
        Exam(
            id="ssc-graduate",
            name="SSC graduate jobs, first exam",
            about="SSC CGL Tier-I",
            career="ssc-officer",
            notice="SSC graduate exam notice, 2026",
            url=HttpUrl(
                "https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/"
                "Notice_of_adv_cgl_2026.pdf"
            ),
            pass_rule=SSC_RULE,
            parts=_ssc("reasoning", "awareness", "maths", "english"),
        ),
        Exam(
            id="ssc-clerk",
            name="SSC clerk, first exam",
            about="SSC CHSL Tier-I",
            career="ssc-clerk",
            notice="SSC clerk exam notice, 2026",
            url=HttpUrl(
                "https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/"
                "Notice_of_adv_chsl_2026.pdf"
            ),
            pass_rule=SSC_RULE,
            parts=_ssc("english", "reasoning", "maths", "awareness"),
        ),
    ]
}
