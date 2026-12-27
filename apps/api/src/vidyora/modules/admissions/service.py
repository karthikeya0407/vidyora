"""Reads our college admission guides from admissions.json.

Every fact in that file was read in an official document or on an official website. Dates and fees
belong to the year named in the guide. Never move them to the next year: read the new notice first.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import TypeAdapter

from vidyora.modules.admissions.schemas import Guide

FILE = Path(__file__).with_name("admissions.json")


@lru_cache
def all_guides() -> list[Guide]:
    return TypeAdapter(list[Guide]).validate_json(FILE.read_bytes())
