"""What the AI has cost. Nothing here says who asked or what they asked."""

from datetime import date

from sqlalchemy import BigInteger, Date, Integer, text
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base

ZERO = text("0")


class AISpending(Base):
    __tablename__ = "ai_spending"

    # The first day of the month.
    month: Mapped[date] = mapped_column(Date, primary_key=True)
    # A billionth of a US dollar. Whole numbers, so nothing is lost to rounding.
    nanodollars: Mapped[int] = mapped_column(BigInteger, server_default=ZERO)
    calls: Mapped[int] = mapped_column(Integer, server_default=ZERO)
    input_tokens: Mapped[int] = mapped_column(BigInteger, server_default=ZERO)
    output_tokens: Mapped[int] = mapped_column(BigInteger, server_default=ZERO)
