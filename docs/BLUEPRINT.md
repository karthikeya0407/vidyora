# VIDYORA Blueprint

LEARN. BUILD. EVOLVE.

Version 0.1, 26 December 2026. **Status: approved 26 December 2026.** Progress is tracked in [STATUS.md](STATUS.md).

Contents: 1 Environment · 2 Project creation · 3 Architecture · 4 Folders · 5 Database · 6 Feature matrix · 7 Roadmap and risks · 8 First milestone · 9 Decisions for you

---

## 1. Environment assessment

Checked on your computer on 26 December 2026.

| Tool | What it is for | Found | Verdict |
|---|---|---|---|
| Node.js | Runs the website code | 26.13.1 (long-term support) | Ready |
| npm | Downloads website libraries | 11.20.0 | Ready |
| Python | Runs the backend | 3.12.10 and 3.10 (plus 3.15.1 through uv) | Usable; we will add 3.14, see below |
| uv | Installs Python versions and libraries | 0.13.5 | Ready |
| Git | Saves the history of your code | 2.56.1, name and email set | Ready |
| Docker Desktop | Runs the database in an isolated box | 29.10.1, running | Ready |
| Docker Compose | Starts several boxes together | 5.8.1 | Ready |
| WSL 2 | Linux layer that Docker needs | Working | Ready |
| VS Code | Code editor | Installed | Ready |
| GitHub CLI | Online backup of code | Installed; sign-in not checked | Optional |

**Nothing essential is missing.** The one addition is Python 3.14. It gets full bug fixes until October 2027, while 3.12 now gets security fixes only. Python 3.15 is only two months old, so some libraries may not support it yet. uv installs 3.14 beside your other versions without changing them, and no administrator rights are needed.

**Update after approval:** Windows Smart App Control blocks that Python, so the backend and Python 3.14 run inside Docker instead. See [decision 1](decisions/0001-backend-runs-in-docker.md).

### Your hardware

Ryzen 7 (6 cores), 15.2 GB RAM, RTX 4050 laptop GPU, 116 GB free on C:. This is enough for VIDYORA.

### Two things to know

1. **Memory is nearly full.** Only about 1 GB was free during the check. Containers from two other projects (`knowrix` and `vaynex`) are running. Pausing the ones you don't need, in Docker Desktop, will make development smoother. I have not touched them.
2. **The usual ports are taken.** A port is a numbered door that a program listens on. Your other projects use 5432, 6379 and 8000. VIDYORA will use its own, all checked and free:

| Service | Port |
|---|---|
| Website | 3100 |
| Backend API | 8100 |
| PostgreSQL | 5532 |

### Version choices

| Component | Choice | Reason |
|---|---|---|
| Next.js / React | 16.5 / 19.3 | Current releases |
| TypeScript | **6.0.3, not 7.1** | Next.js's code checker currently requires a version below 6.1 |
| Tailwind CSS | 4.3 | Current release |
| FastAPI / Pydantic | 0.168 / 2.14 | Current releases |
| SQLAlchemy / Alembic | 2.1 / 1.20 | Database access / database change history |
| PostgreSQL + pgvector | **18, not 19** | 19 is one month old; 18 is mature |

### Accounts needed later

None are needed for the first milestone.

| Account | Needed in | Cost |
|---|---|---|
| AI provider API key | Phase 2 | Pay per use, see section 7 |
| Google Cloud key for YouTube | Phase 3 | Free daily quota |
| Email sending service | Phase 1, before real users | To be chosen; a local test inbox is used until then |
| Hosting, domain and file storage | Phase 9 | To be chosen |

---

## 2. Project creation plan

**Location:** the project was started in `C:\dev\vidyora` and moved to `E:\github projects\vidyora` on 26 December 2026 at the owner's request. No old project folder will be read or reused.

1. Create the project folder and turn on Git.
2. Add `.gitignore` **before anything else**, so secrets can never be saved into history.
3. Add `.env.example`, which lists setting names with no real secrets. Your real `.env` stays only on your computer.
4. Save this blueprint in `docs/`.
5. Create the backend, then the database, then the website.
6. Run all checks and make the first commit.

None of this needs administrator rights.

---

## 3. System architecture

```
 Browser (mobile, tablet, desktop)
        |
        v
 WEBSITE   Next.js, port 3100
        |  requests go through /api
        v
 BACKEND   FastAPI, port 8100
   |  login, permissions, business rules, progress maths
   |
   +--> PostgreSQL + pgvector   all data, AI search, job queue
   +--> File storage            PDFs, images, submissions
   +--> AI gateway --> AI provider
   +--> Connectors --> YouTube, official sources
        ^
        |
 WORKER    same Python code, separate process
           PDF reading, AI evaluation, news refresh, reminders
```

### Why each technology

| Choice | Plain explanation |
|---|---|
| **Next.js + TypeScript** | Fast pages that search engines can read. TypeScript catches many mistakes before you run the code. |
| **FastAPI + Pydantic** | Python has the strongest AI libraries. Pydantic rejects badly shaped data automatically. |
| **Modular monolith** | One backend divided into clear modules, not dozens of separate services. Much easier to run and debug, and a module can be split out later. |
| **PostgreSQL + pgvector** | One database for ordinary data and AI similarity search. |
| **Procrastinate** (job queue) | Runs slow work in the background with retries, using PostgreSQL itself. |
| **Docker Compose** | Starts the database the same way every time. |

### Deliberately postponed

- **Redis:** PostgreSQL can handle the queue and early caching. Add Redis when measurements show a need.
- **LangGraph:** most AI features here are a single call with a structured answer. We add it only for a workflow that truly needs several steps, and roadmap generation is the first candidate.
- **Separate vector database and Kubernetes:** no benefit at this size.

### How AI is used

Every AI call goes through one **AI gateway**. It chooses the model, limits spending, applies timeouts and retries, validates the answer and logs the cost. Changing provider later means changing one module.

| Ordinary code decides | AI helps with |
|---|---|
| Who can see what | Explaining concepts |
| Eligibility rules | Explaining why someone is or isn't eligible |
| MCQ and numeric marking | Feedback on written answers, against a rubric |
| Schedules and progress percentages | Suggesting topics and their order |
| Skill level calculation | Describing next steps |

**Search with sources (RAG).** Ingest → read → tag → split → embed → keyword search + meaning search → merge → rerank → assemble → answer → check citations → evaluate. If the evidence is weak, VIDYORA says so rather than guessing.

**Untrusted content.** Text inside uploaded files and web pages is treated as data, never as instructions. AI tools run with the student's own permissions, so a malicious PDF cannot reach another student's data.

### Login and security

- Argon2 password hashing and server-side sessions in secure, HttpOnly cookies, so page scripts cannot steal them.
- Two checks on every request: "is this role allowed?" and "does this record belong to this person?"
- Student-owned tables also get PostgreSQL row-level security as a second barrier.
- Uploads: type and size checks, malware scan, private storage, short-lived links.

### Design system

**Light theme**, chosen by the owner: white pages, dark text (#031716) and the six brand colours for buttons, links and drawings. Panels use a pale tint of #0A7075 (`--color-mist`). Measured contrast, where normal text needs at least 4.5:

| Combination | Ratio | Rule |
|---|---|---|
| #031716 on white | 18.5 | Main text |
| #0A7075 on white | 5.9 | Links and small coloured text |
| White on #0A7075 / #274D60 | 5.9 / 9.1 | Buttons and messages |
| #031716 on #0C969C | 5.2 | Chosen answers: dark text on bright teal |
| #0C969C on white | 3.6 | **Lines, icons and large text only** |
| #6E8A3E on white | 3.9 | Drawings and large text only |

Errors will be shown with an icon and clear words, because your palette has no red.

**Logo.** Original files go in `apps/web/public/brand/`. One `BrandLogo` component will be used everywhere, so proportions cannot be distorted. A white emblem disappears on a light background, so there it will sit on a dark brand panel, not be recoloured.

---

## 4. Folder structure

```
vidyora\
├─ apps\
│  ├─ web\                     WEBSITE
│  │  ├─ public\brand\         official logo files only
│  │  └─ src\
│  │     ├─ app\               pages; each folder is a web address
│  │     │  ├─ (marketing)\    landing page
│  │     │  ├─ (auth)\         login, registration
│  │     │  └─ (student)\      dashboard, roadmap, learn, mentor...
│  │     ├─ components\ui\     reusable buttons, cards, inputs
│  │     ├─ features\          screens' logic, one folder per module
│  │     ├─ lib\               API client and helpers
│  │     └─ styles\            brand colours and spacing
│  └─ api\                     BACKEND
│     ├─ src\vidyora\
│     │  ├─ core\              settings, database, security, logging
│     │  ├─ modules\           one folder per feature
│     │  │  ├─ identity\       accounts, sessions, consent, guardians
│     │  │  ├─ profiles\       onboarding and student profile
│     │  │  ├─ careers\        careers, pathways, comparison
│     │  │  ├─ roadmaps\       roadmaps and milestones
│     │  │  ├─ resources\      library, PDFs, videos, practice sites
│     │  │  ├─ assignments\    assignments, projects, submissions
│     │  │  ├─ assessments\    mock tests and analytics
│     │  │  ├─ mentor\         chat, citations, learning memory
│     │  │  ├─ planner\        daily and weekly plans
│     │  │  ├─ skills\         Skill Passport
│     │  │  ├─ opportunities\  scholarships, admissions, places
│     │  │  ├─ news\           updates
│     │  │  ├─ community\      groups and moderation
│     │  │  ├─ portfolio\      resume and portfolio
│     │  │  └─ notifications\  reminders
│     │  ├─ ai\                gateway, prompts, RAG, safety
│     │  ├─ connectors\        YouTube, official sources, storage
│     │  └─ worker\            background jobs
│     ├─ migrations\           history of database changes
│     └─ tests\                unit, integration, authorization
├─ evals\                      AI quality test questions and scoring
├─ e2e\                        full journeys in a real browser
├─ data\seed\                  starter careers and sources, with citations
├─ infra\                      Docker files, deployment, backups
├─ docs\                       blueprint, decisions, guides, STATUS.md
├─ scripts\                    simple start, test and check commands
├─ .env.example                setting names, no secrets
├─ .gitignore
├─ compose.yaml
└─ README.md
```

Each backend module has the same four files: `models.py` (tables), `schemas.py` (data shapes), `service.py` (rules) and `router.py` (web addresses). Learn one and you can read them all. Folders are created when their phase starts, not as empty shells.

---

## 5. Database design

**Main rule:** shared knowledge ("what a doctor needs") is separate from student data ("what Asha has completed").

### Shared knowledge

| Group | Tables |
|---|---|
| Sources | `sources`, `source_checks` (every important fact points here) |
| Education | `countries`, `education_systems`, `qualifications`, `subjects`, `topics`, `topic_prerequisites` |
| Careers | `career_categories`, `careers`, `career_facts`, `career_relations`, `pathways`, `pathway_steps`, `exams`, `certifications` |
| Skills | `skills`, `skill_levels`, `career_skills`, `topic_skills` |
| Learning content | `resources`, `videos`, `practice_sites`, `resource_topics`, `document_chunks` |
| Assessment content | `assignments`, `rubrics`, `rubric_criteria`, `questions`, `tests`, `test_questions` |
| Opportunities | `organizations`, `places`, `opportunities`, `eligibility_rules`, `news_items` |

### Student data

| Group | Tables |
|---|---|
| Identity | `users`, `sessions`, `roles`, `consents`, `guardian_links`, `audit_events` |
| Profile | `student_profiles` (place, studies, learning, study time), `career_goals`, `profile_items` (subjects, interests, skills, strengths, difficulties) |
| Roadmap | `roadmaps`, `roadmap_versions`, `milestones`, `milestone_links`, `milestone_progress` |
| Learning | `activities`, `bookmarks`, `notes`, `reading_progress`, `uploads` |
| Assessment | `submissions`, `evaluations`, `criterion_scores`, `test_attempts`, `attempt_answers` |
| Skills | `skill_evidence`, `skill_states` |
| Planning | `study_plans`, `plan_tasks`, `notifications` |
| Mentor | `conversations`, `messages`, `message_citations`, `learning_memory`, `ai_runs` |
| Saved items | `saved_opportunities`, `certificates`, `portfolio_items`, `resumes` |
| Community | `groups`, `group_members`, `posts`, `reports`, `moderation_actions` |

Projects are assignments with `type = project`, so submission and feedback are built only once.

### Key relationships

```
users 1─1 student_profiles 1─* career_goals *─1 careers 1─* pathways
                                   |                 |
                                   v                 *─* skills
                                roadmaps 1─* roadmap_versions 1─* milestones
                                                                   |
                    +---------------+--------------+---------------+
                    v               v              v               v
                resources        videos       assignments        tests
                    |               |              |               |
                    v               v              v               v
                activities      activities    submissions     test_attempts
                                                   |               |
                                                   +-> evaluations-+
                                                          |
                                                          v
                                          skill_evidence --> skill_states
                                                          |
                                                          v
                                                      plan_tasks
```

### Important rules

- **Roadmaps are versioned.** Recalculating creates a new version. Completed work is attached to topics and skills, so it survives a change of goal.
- **Skills need evidence.** A `skill_states` row is calculated only from `skill_evidence`; nobody can type in a level.
- **Facts need sources.** `career_facts` stores the claim, country, source, last verified date and whether it is *official*, *trusted third party*, *AI suggestion* or *unverified*.
- **Custom careers are normal careers** with `origin = student` and unverified facts, so no developer work is needed.
- **All tables** get primary keys, foreign keys, time stamps, constraints and indexes on fields used for searching.

---

## 6. Feature matrix

`Ph` is the build phase. **Every row is currently Pending.**

### Product features

| Part | Feature | Requirements covered | Ph |
|---|---|---|---|
| 4 | Onboarding | Step by step; skippable questions; why we ask; custom answers; follow-ups; editing; country-aware | 1 |
| 4 | Profile | Location, education, stream, subjects, interests, goals, skills, strengths, weaknesses, language, preferences, time, schedule, budget | 1 |
| 5 | Career discovery | Browse, search, custom careers, interest matching | 2 |
| 5 | Career profiles | All listed fields, with official and general advice separated | 2 |
| 6 | Roadmap generation | All 20 roadmap elements; milestone details; realistic durations with uncertainty | 2 |
| 6 | Roadmap control | Complete, pause, resume, recalculate, change ambition, compare, change study time, revisit | 2 |
| 7 | Resource library | All document types; search, filters, bookmarks, organising; origin and licence labels | 3 |
| 7 | PDF learning | Viewer, page navigation, progress, notes, permitted downloads, student uploads | 3 |
| 7 | AI revision notes | Generated from readable documents and labelled as AI | 5 |
| 8 | YouTube Hub | All video types; verified card details; reason for recommendation; no invented data or watch time | 3 |
| 9 | Assignments | Levels, all types, full instructions, rubric and hints | 4 |
| 9 | Submissions and evaluation | Text, PDF, documents, images, code, links; rubric feedback that teaches | 4 |
| 10 | Practice explorer | Expandable list, personalised reasons, verified price status, no false tracking | 3 |
| 11 | Mock tests | All exam categories; topic and full tests; timed; randomised; all question types | 4 |
| 11 | Test analytics | Scores, explanations, time, history, strong and weak areas, revision; AI questions labelled | 4 |
| 12 | News | All categories, source details, dates, deadlines, scheduled refresh, notifications | 7 |
| 13 | Opportunity finder | All types and filters; transparent eligibility; no guarantees | 7 |
| 14 | Where Can I Grow? | Institutions, communities and events; verified addresses, sites and programmes | 7 |
| 15 A–D | Mentor teaching | All subjects, personal level, explanation modes, English/Hindi, optional checking questions | 5 |
| 15 E | PDF and image doubts | Parsing, OCR, vision; honest failure messages | 5 |
| 15 F | Maths | Structured steps, calculated by code, verified | 5 |
| 15 G | Programming | Explain and correct errors; code runs only in isolation, if added | 5 |
| 15 H–I | Integration | Uses permitted roadmap, assignment, test, planner and skill data as each becomes available | 5–6 |
| 15 J–K | Chat interface | All listed controls and all 10 chat modes | 5 |
| 15 L | Learning memory | Useful facts only; view, edit, export, delete; limited retention | 5 |
| 16 | Planner | Daily and weekly plans; all task types; reschedule, pause, priorities, reminders, review; overload limits | 6 |
| 16 | Adaptation | Changes method, resources, difficulty and roadmap after difficulty | 6 |
| 17 | Skill Passport | Levels, evidence, history, improvement, next step | 6 |
| 18 | Project Lab | All disciplines, three levels, milestones, submission, feedback | 8 |
| 19 | Comparison and goal change | Fair comparison, transferable skills, preserved progress (basic version in 2) | 2, 8 |
| 20 | Guardian consent | Linking and consent needed before minors join | 1 |
| 20 | Parent and mentor dashboard | Permission-controlled summaries; private chats stay private | 8 |
| 21 | Community | Discussions, groups, collaboration, mentorship, events, moderation, reporting, spam and age safeguards | 8 |
| 22 | Resume and portfolio | All record types, based on evidence; nothing invented | 8 |
| 23 | Dashboard | Answers all 10 questions; grows as modules arrive; responsive and accessible | 1–8 |

### Foundations

| Part | Area | How it is met | Ph |
|---|---|---|---|
| 3 | Clean start | New directory, Git, safe environment settings | 0 |
| 24 | Design system and logo | Six colours, reusable components, brand assets directory | 0 |
| 25 | Architecture | Section 3 | 0 |
| 26 | Database | Section 5; migrations from the first table | 0+ |
| 27 | AI gateway | Structured answers, versions, limits, cost logs | 2 |
| 27 | RAG | Full 14-step pipeline | 5 |
| 27 | AI safety and evaluation | Tool limits, injection tests, evaluation datasets, human approval | 2+ |
| 28 | Source verification | Source records, labels, verification dates, abstaining | 2+ |
| 29 | Security | Authentication, access control, isolation, uploads, rate limits, audit | 1+ |
| 29 | Privacy and minors | Consent, minimum data, export, correction, deletion, safety reporting | 1+ |
| 29 | Backups and recovery | Automatic backup and a **tested** restore | 9; basic earlier |
| 30 | Testing | All 10 test types, added with each feature | 0+ |
| 32 | Guidance and status | Explained steps and `docs/STATUS.md` | All |

### The 15 required test scenarios

| Scenario | First testable in |
|---|---|
| 1–5: doctor, analyst, creative, lawyer, Python developer | Phase 2 |
| 6–8: second language (not Telugu), PDF, image question | Phase 5 |
| 9–10: assignment, poor mock test | Phase 4 (adaptation in 6) |
| 11: changed goal | Phase 2 |
| 12–13: scholarships, admissions | Phase 7 |
| 14: limited-time schedule | Phase 6 |
| 15: accessing another student's data | **Phase 1, then tested in every phase** |

---

## 7. Implementation roadmap

| Phase | Result you can see | Depends on |
|---|---|---|
| 0 Foundation | Branded page connected to backend and database | None |
| 1 Accounts and profile | Register, log in, complete onboarding | 0 |
| 2 Career intelligence | Choose a goal and receive a roadmap | 1, AI key |
| 3 Learning | Each milestone has real videos and resources | 2, YouTube key |
| 4 Assessments | Submit work, take tests, see weak areas | 2, 3 |
| 5 VIDYORA AI | Mentor that knows your context and cites sources | 2–4 |
| 6 Adaptive learning | "What should I do today?" and Skill Passport | 3–5 |
| 7 Opportunities | Verified scholarships and news | 1, 2 |
| 8 Advanced | Projects, parents, community, portfolio | 4–6 |
| 9 Production | Safe public launch | All launched features |

### Changes I recommend to your order

1. **Guardian consent moves from Phase 8 to Phase 1.** Your first scenario is a 10th-class student, who is usually a minor.
2. **The AI gateway moves from Phase 5 to Phase 2**, because roadmaps need it.
3. **A simple "today" card arrives in Phase 2.** It shows the next milestone step. The full planner stays in Phase 6.
4. **Pilot after Phase 4**, with a small group of adults or properly consented students, before building the rest.
5. **Community opens last.** It needs real people to moderate it, not only software.

### Main risks

| Risk | Why it matters | Plan |
|---|---|---|
| **Children's data law** | India's DPDP framework treats under-18s as children, requires verifiable parental consent, and restricts tracking and behavioural monitoring. The school exemption is limited, and VIDYORA may not qualify. | Consent in Phase 1, minimum data, no advertising. **Get a lawyer's advice before any minor uses it.** |
| **AI provider rules for minors** | Anthropic, for example, expects safeguards, AI disclosure and a public compliance statement. | Build these in; read the full terms before Phase 2 |
| **Wrong career advice** | Could affect a student's life | Sources, dates, labels, abstaining, human review |
| **Knowledge coverage** | "Every career, every country" cannot be verified on day one | Structure supports all; verified content starts with India and about 10 varied careers; the rest is labelled unverified |
| **YouTube limits** | Google's current documentation indicates about 100 searches a day by default | Save useful results within YouTube's terms, share between students, ask for more quota |
| **AI cost** | Grows with every student | Limits per student, smaller models for simple work, caching |
| **Hindi quality** | May be weaker than English | Separate evaluation sets reviewed by fluent speakers |
| **Project size** | Very large for one beginner | Small verified milestones; every phase is useful alone |

### AI cost example

Assumption: one mentor reply uses 4,000 input tokens and 800 output tokens (including thinking), and a very active student asks 20 questions a day for 30 days (600 replies). Claude list prices, before caching:

| Model | Price per million, input / output | One very active student per month |
|---|---|---|
| Claude Haiku 5.5 | from $0.10 / $0.50 | from about $0.50 |
| Claude Sonnet 5.6 | $2 / $10 | about $9.60 |

This is why the gateway picks the model by task. We will compare quality in evaluations before settling on models.

### Not yet confirmed

- The exact date India's child-data duties take effect. I believe it is around May 2027, but could not confirm it.
- The exact YouTube search quota and data-storage rules. Google's pages show different versions, so we check your own console in Phase 3.
- Full wording of the AI provider's rules for minors. I have seen summaries only.

### Sources

- [LiveLaw: DPDP child-data rules and ed-tech](https://www.livelaw.in/articles/dpdp-child-data-rules-demand-edtech-platforms-555317)
- [DSCI: India's framework for children's data](https://www.dsci.in/article/content/indias-framework-processing-childrens-data-and-disability-related-information)
- [DPDP Rule 12](https://dpdpa.com/dpdparules/rule12.html)
- [Google: YouTube quota costs](https://developers.google.com/youtube/v3/determine_quota_cost)
- [Anthropic: organizations serving minors](https://support.claude.com/en/articles/9307344-responsible-use-of-anthropic-s-models-guidelines-for-organizations-serving-minors)
- [Anthropic: models and prices](https://platform.claude.com/docs/en/models/overview)

---

## 8. First milestone: "The lights turn on"

**Goal:** open `http://localhost:3100` and see a branded VIDYORA page confirming that the website, backend and database are talking to each other.

| Step | What is built | How we know it works |
|---|---|---|
| 0.1 | Directory, Git, `.gitignore`, `.env.example`, docs | First commit exists; a test secret file is ignored |
| 0.2 | PostgreSQL + pgvector in Docker | Database reports healthy on port 5532 |
| 0.3 | FastAPI with a health check and first migration | `http://localhost:8100/docs` opens; tests pass |
| 0.4 | Next.js with brand colours, type and logo | Page looks right on mobile and desktop |
| 0.5 | Website shows live system status | Stopping the database changes the status; restarting restores it |
| 0.6 | One command to check everything; README; STATUS | All checks pass from a fresh start |

**Not included:** login, AI and career features. Accounts begin in Phase 1.

---

## 9. Decisions for you

| Decision | My recommendation | Needed by |
|---|---|---|
| Approve this blueprint and milestone | Yes | Now |
| Logo file | Please attach it; it did not arrive with your message | Step 0.4 |
| First country for verified content | India, with the structure open to all countries | Phase 2 |
| Who can join the first pilot | Adults only, until consent has had legal review | Phase 1 |
| AI provider and monthly limit | Start with a small prepaid limit | Phase 2 |
