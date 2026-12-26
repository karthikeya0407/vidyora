# VIDYORA

Learn. Build. Evolve.

A student guidance platform that turns an ambition into a personal roadmap. It is in early development: see [docs/STATUS.md](docs/STATUS.md) for what works today and [docs/BLUEPRINT.md](docs/BLUEPRINT.md) for the full plan.

## Before you start

You need Docker Desktop (open and running), Node.js 26 and PowerShell 7. Python is not needed on your computer because the backend runs inside Docker.

Open PowerShell in the project folder: `cd "E:\github projects\vidyora"`. The quotation marks matter because the path has a space. Administrator rights are not needed.

## Everyday commands

| Command | What it does |
|---|---|
| `.\scripts\setup.ps1` | First time only: creates your private `.env` file and installs website libraries |
| `.\scripts\start.ps1` | Starts everything. Keep the window open; press Ctrl+C to stop the website |
| `.\scripts\check.ps1` | Runs all tests and checks. Use a second window while VIDYORA is running |
| `.\scripts\check.ps1 -Browser` | The same, plus complete journeys in Microsoft Edge |
| `.\scripts\stop.ps1` | Stops the database and backend. Your data is kept |

## Addresses

| Address | What it is |
|---|---|
| http://localhost:3100 | The website |
| http://localhost:8100/docs | A guide to the backend that you can try out |
| http://localhost:8025 | Test mailbox: every email VIDYORA sends lands here, and nothing goes to real people |
| http://localhost:8100/health/ready | Backend and database check |

## If something goes wrong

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
| `apps/web` | Website (Next.js, TypeScript) |
| `apps/api` | Backend (Python, FastAPI) and database migrations |
| `e2e` | Tests that use VIDYORA like a person, in a real browser |
| `docs` | Plan, status and decisions |
| `scripts` | The commands above |
