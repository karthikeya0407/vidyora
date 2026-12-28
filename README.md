# VIDYORA

**Learn. Build. Evolve.**

VIDYORA helps students turn "I want to become a doctor" into clear steps they can follow. Every requirement links to its official source, so students don't have to rely on guesses.

![The VIDYORA home page, with a ring of particles and the words "Every dream deserves a roadmap"](docs/images/home.png)

> **In development.** VIDYORA runs on your own computer and is not open to the public yet. The AI gives sample answers until you add your own key.

## What it does today

- **Explore careers:** 39 careers checked against official sources in India, with a roadmap for each, and 925 more jobs in every field from the free O*NET® list of the U.S. Department of Labor ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Search by name, field or education.
- **Follow a roadmap:** mark steps as done or "Not for me", and always see what comes next.
- **Study for free:** 65 textbooks, courses, past papers and virtual labs, matched to roadmap steps. Search, filter and save them.
- **Practise for exams:** short tests in maths, reasoning, English and general awareness, and four full-length bank and SSC exams with separately timed parts and marks taken off for wrong answers. Every answer is explained, and weak topics are marked.
- **What to do today:** a daily plan that fits the student’s own study time, from their roadmap, weak topics and unfinished work. They can tick tasks, add their own, move one to the next study day, take a break and count down to an exam.
- **Find scholarships:** 25 government and foundation scholarships read on official websites, with last dates, amounts and rules. Saved ones show their last dates in the study plan. Private answers such as community or disability stay in the browser.
- **Videos:** 42 chosen lessons from official channels, matched to the careers and played inside VIDYORA.
- **Projects:** 34 small projects of our own for every career we have, with steps to follow. A started one is in the daily plan, and a finished one is in the Skill Passport and can go straight into the resume.
- **Resume:** students write a resume with a live preview, started from what they already told us, and save it as a PDF. No AI is used.
- **Skill Passport:** a level in maths, reasoning, English and general awareness, worked out only from practice test answers, with the tests behind it and one next step.
- **Never miss an exam date:** 36 entrance and government exams with dates from official websites, sorted by what to do now. One click adds an exam to the study plan.
- **Get a college seat:** 8 guides to admissions after an exam or Class 12, such as JoSAA, MCC, CLAT and Telangana’s DOST: the steps, fees, papers, and how students lose a seat. Read in official documents.
- **Read the news:** notices from the National Testing Agency, AICTE and NASA, collected every three hours. Each title opens the original.
- **Learn your way in the chat:** students choose how it explains, tell it what to remember, and decide whether it may use their practice results. Answers are samples until you add an AI key.
- **Ask about your own PDF:** students choose up to 5 pages of a PDF they are reading, see exactly what will be sent, and ask questions about them. It works with scanned pages and diagrams too.
- **Ask about a photo:** students photograph a question or their own working and ask about it. Hidden details, such as where it was taken, are removed first.
- **Practise writing:** 12 tasks such as essays, emails and reports, as bank and civil services exams ask for. Drafts save as you type, and a checklist helps students check their own work. Feedback shows a marked sample until you add an AI key.
- **Read your own PDFs:** add books and class notes, write notes on any page, and carry on where you stopped.
- **Chat with an AI mentor:** ask about any school or college subject, your study plan or your roadmap. It remembers the chat and shows maths, tables and code. *Sample answers for now.*
- **Tell it about you:** six short questions, and every one can be skipped.
- **Stay in control:** download everything VIDYORA stores about you, correct it, or delete your account.

### A roadmap with official sources

![A roadmap to becoming a doctor. The first step is done, and each step links to the National Medical Commission](docs/images/roadmap.png)

When something could not be confirmed, the page says so instead of guessing.

### Your next step, ready when you log in

![The dashboard, showing Class 12 at the start, Doctor at the end, and the next step](docs/images/dashboard.png)

### A chat that keeps facts and AI apart

![A saved chat in practice mode, with a sample answer that shows a formula and code](docs/images/chat.png)

When an answer uses an official fact, VIDYORA shows that fact and its source below it, word for word.

<details>
<summary>More screenshots</summary>

The career explorer:

![Careers grouped by department, each with a drawn picture and a short description](docs/images/careers.png)

The roadmap on a phone:

<img src="docs/images/roadmap-phone.png" alt="The same roadmap on a phone screen" width="320">

</details>

The student in these pictures is made up.

## How it protects students

- **Private by design:** PostgreSQL itself shows students only their own profile, progress, saved resources and scholarships, PDFs, notes and chats, even if the code forgets to check.
- **Permission before AI:** nothing goes to an AI company until the student agrees. The page shows what the AI is told about them, and their name and email are never added.
- **Limited spending:** there is a monthly limit for everyone together. Students have no daily message limit.
- **Adults only for now:** students under 18 cannot join until parental consent has had legal review.
- **Usable by more people:** automatic accessibility checks run on the main pages, at desktop and phone sizes.

## Built with

| Part | Technology |
|---|---|
| Website | Next.js 16, React 19, TypeScript, Tailwind CSS 4 |
| PDF reader | Mozilla PDF.js |
| Backend | Python 3.14, FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL 18 |
| AI | Claude Sonnet 5.6, through one replaceable module |
| Tests | pytest, Vitest, Playwright, axe |
| Running it | Docker Compose |

## What comes next

Reminders. See [what works today](docs/STATUS.md) and [the full plan](docs/BLUEPRINT.md) and [how it can go online for free](docs/HOSTING.md).

## Run it yourself

You need Windows, [Docker Desktop](https://www.docker.com/products/docker-desktop/) (open and running), Node.js 26 and PowerShell 7. Python is not needed, because the backend runs inside Docker. Administrator rights are not needed.

In PowerShell:

```powershell
git clone https://github.com/karthikeya0407/vidyora.git
cd vidyora
.\scripts\setup.ps1
.\scripts\start.ps1
```

Then open http://localhost:3100. Confirmation emails arrive in the test mailbox at http://localhost:8025.

### Everyday commands

| Command | What it does |
|---|---|
| `.\scripts\setup.ps1` | First time only: creates your private `.env` file and installs website libraries |
| `.\scripts\start.ps1` | Starts everything. Keep the window open; press Ctrl+C to stop the website |
| `.\scripts\check.ps1` | Runs all tests and checks. Use a second window while VIDYORA is running |
| `.\scripts\check.ps1 -Browser` | The same, plus complete journeys in Microsoft Edge |
| `.\scripts\add-ai-key.ps1` | Asks for your AI key without showing it, and saves it in your private `.env` file |
| `.\scripts\ratings.ps1` | Counts how many real answers students found helpful. No names, questions or answers |
| `.\scripts\try-ai.ps1` | Asks the real AI 37 test questions and for feedback on 8 answers, and writes two reports. Needs an AI key and costs about 40 cents |
| `.\scripts\stop.ps1` | Stops the database and backend. Your data is kept |

### Addresses

| Address | What it is |
|---|---|
| http://localhost:3100 | The website |
| http://localhost:8100/docs | A guide to the backend that you can try out |
| http://localhost:8025 | Test mailbox: every email VIDYORA sends lands here, and nothing goes to real people |
| http://localhost:8100/health/ready | Backend and database check |

### If something goes wrong

| You see | What to do |
|---|---|
| "Docker could not start VIDYORA" | Open Docker Desktop, wait until it says it is running, then run `start.ps1` again |
| "port is already allocated" | Another program uses port 8100, 8025 or 5532. Close it, or ask for the port to be changed |
| "running scripts is disabled" | Run `Set-ExecutionPolicy -Scope Process RemoteSigned`, which affects only that window |
| "Run scripts/setup.ps1 first" | A new setting is needed. Run `.\scripts\setup.ps1` again; it keeps your existing settings |
| Page says the database has stopped | Run `start.ps1` again |
| Password error after recreating `.env` | The database keeps its first password. Restore the old `.env`; do not delete the database unless you are happy to lose its data |

## Where things are

| Folder | Contents |
|---|---|
| `apps/web` | Website |
| `apps/api` | Backend and database migrations |
| `e2e` | Tests that use VIDYORA like a person, in a real browser |
| `docs` | Plan, status and decisions |
| `scripts` | The commands above |
