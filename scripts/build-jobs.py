"""Makes jobs.json from the O*NET database. Run it again when a new version comes out.

Download these files from https://www.onetcenter.org/database.html (CSV) into one folder:
occupation_data.csv, task_statements.csv, job_zones.csv, job_titles.csv
Then, from the project folder:  python scripts/build-jobs.py "C:/path/to/that/folder"
"""

import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

OUTPUT = Path(__file__).parents[1] / "apps/api/src/vidyora/modules/jobs/jobs.json"
MOST_TASKS = 8

# The first two digits of an O*NET code are its field. These are our own short names.
FIELDS = {
    "11": "Management",
    "13": "Business and finance",
    "15": "Computers and mathematics",
    "17": "Engineering and architecture",
    "19": "Science",
    "21": "Community and social work",
    "23": "Law",
    "25": "Teaching and libraries",
    "27": "Arts, design, media and sport",
    "29": "Health",
    "31": "Health support",
    "33": "Police, fire and security",
    "35": "Food and cooking",
    "37": "Cleaning and gardening",
    "39": "Personal care and service",
    "41": "Sales",
    "43": "Office work",
    "45": "Farming, fishing and forestry",
    "47": "Building and construction",
    "49": "Installation and repair",
    "51": "Factories and production",
    "53": "Transport and delivery",
    "55": "Armed forces",
}

# A student's goal can be 100 characters long, and this title is longer.
SHORTER = {
    "51-4033.00": "Grinding, Lapping, Polishing, and Buffing Machine Operators, Metal and Plastic",
}

# careers.json already has these with steps checked for India.
ALREADY_CHECKED = {
    "13-1071.00",  # Human Resources Specialists
    "15-1252.00",  # Software Developers
    "15-1254.00",  # Web Developers
    "15-2051.00",  # Data Scientists
    "17-1011.00",  # Architects, Except Landscape and Naval
    "17-2051.00",  # Civil Engineers
    "17-2141.00",  # Mechanical Engineers
    "23-1011.00",  # Lawyers
    "29-1021.00",  # Dentists, General
    "29-1051.00",  # Pharmacists
    "29-1123.00",  # Physical Therapists
    "29-1131.00",  # Veterinarians
    "29-1141.00",  # Registered Nurses
    "47-2111.00",  # Electricians
}


def main(folder: Path) -> None:
    def rows(name: str) -> list[dict[str, str]]:
        with (folder / f"{name}.csv").open(encoding="utf-8-sig", newline="") as file:
            return list(csv.DictReader(file))

    code = "O*NET-SOC Code"
    zones = {row[code]: int(row["Job Zone"]) for row in rows("job_zones")}
    tasks, names = defaultdict(list), defaultdict(dict)
    for row in rows("task_statements"):
        tasks[row[code]].append((row["Task Type"] != "Core", row["Task"]))
    for row in rows("job_titles"):
        for name in (row["Job Title"], row["Short Title"]):
            if name and name.lower() != row["Title"].lower():
                names[row[code]].setdefault(name.lower(), name)

    jobs = []
    for row in rows("occupation_data"):
        # "All Other" is a leftover group for statistics, not a job.
        if row[code] in ALREADY_CHECKED or "All Other" in row["Title"]:
            continue
        title = SHORTER.get(row[code], row["Title"])
        assert len(title) <= 100, title
        jobs.append(
            {
                "slug": re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"),
                "code": row[code],
                "title": title,
                "field": FIELDS[row[code][:2]],
                "summary": row["Description"],
                "education": zones.get(row[code]),
                "tasks": [task for _, task in sorted(tasks[row[code]], key=lambda t: t[0])][
                    :MOST_TASKS
                ],
                "other_names": list(names[row[code]].values()),
            }
        )
    assert len({job["slug"] for job in jobs}) == len(jobs)
    lines = ",\n".join(json.dumps(job, ensure_ascii=False) for job in jobs)
    OUTPUT.write_text(f"[\n{lines}\n]\n", encoding="utf-8", newline="\n")
    print(f"{len(jobs)} jobs written to {OUTPUT}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
