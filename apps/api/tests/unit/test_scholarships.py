"""The scholarships file is complete, and old dates close by themselves."""

from datetime import date

from vidyora.modules.scholarships.service import all_scholarships, listed

CHECKED = date(2026, 12, 26)
STATES = {"Telangana", "Arunachal Pradesh", "Assam", "Manipur", "Meghalaya", "Mizoram"} | {
    "Nagaland",
    "Sikkim",
    "Tripura",
}
OFFICIAL = (
    "https://scholarships.gov.in/",
    "https://telanganaepass.cgg.gov.in/",
    "https://www.sbiashascholarship.co.in/",
    "https://www.scholarships.reliancefoundation.org/",
)


def test_every_scholarship_is_whole_and_from_an_official_website() -> None:
    everything = all_scholarships()
    assert len({one.id for one in everything}) == len(everything) == 25
    for one in everything:
        assert one.apply_url.startswith(OFFICIAL) and one.rules_url.startswith(OFFICIAL), one.id
        assert one.checked_on >= CHECKED, one.id
        # The website compares these with the state names in the onboarding form.
        assert set(one.states) <= STATES, one.id


def states(today: date) -> dict[str, str]:
    return {one.id: one.state for one in listed(today)}


def test_the_last_day_is_open_and_the_next_day_is_closed() -> None:
    assert states(date(2026, 12, 31))["college-csss"] == "open"
    assert states(date(2027, 1, 1))["college-csss"] == "closed"
    assert states(date(2027, 1, 1))["telangana-post-matric"] == "open"


def test_a_missing_date_is_not_guessed() -> None:
    now = states(CHECKED)
    assert now["sc-post-matric"] == "unknown"
    assert now["reliance-ug"] == "closed"


def test_the_soonest_comes_first_and_closed_ones_last() -> None:
    found = listed(CHECKED)
    kinds = [one.state for one in found]
    assert kinds == sorted(kinds, key=["open", "unknown", "closed"].index)
    dates = [one.closes_on for one in found if one.state == "open" and one.closes_on]
    assert dates == sorted(dates)
