# Development status

Last updated: 26 December 2026

## Phase 0: Foundation

| Step | Status | Evidence |
|---|---|---|
| 0.1 Git, secret protection, docs | Completed, tested | `.env` is ignored by Git |
| 0.2 PostgreSQL 18 with pgvector | Completed, tested | Healthy; migration applies and reverses |
| 0.3 Backend health checks | Completed, tested | 6 automated tests |
| 0.4 Branded website | **In progress** | Colours, type and layout done; **blocked on the original logo file** |
| 0.5 Live system status | Completed, tested | 6 automated tests; database and backend stopped and restarted by hand |
| 0.6 Checks, README, status | Completed, tested | `scripts/check.ps1` |

## Phase 1: Accounts and profile

| Step | Status | Evidence |
|---|---|---|
| 1.1 Registration, email confirmation, login, logout, password reset (adults only) | Completed, tested | 41 new backend tests; browser journeys on desktop and phone sizes |
| 1.2 Onboarding and student profile | Completed, tested | 20 new backend tests; 3 new browser journeys on desktop and phone sizes; accessibility checks on every question |
| 1.3 Download, correct and delete your own data | Completed, tested | 9 new backend tests; browser journey on desktop and phone sizes |
| 1.4 Guardian consent | **Blocked** | How a parent must be verified is a legal question. VIDYORA stays adults-only until it is answered |

## Phase 2: Career intelligence

| Step | Status | Evidence |
|---|---|---|
| 2.1 Career explorer: search, career pages with official sources, choosing a goal | Completed, tested | New backend tests in `test_careers.py`; 3 browser journeys on desktop and phone sizes |
| 2.2 Roadmap from official steps: marking steps, next step on the dashboard | Completed, tested | New backend tests in `test_roadmaps.py`; 3 browser journeys on desktop and phone sizes |
| 2.3 AI chat for studies and roadmaps | **Built, real AI not connected yet** | Works with practice answers. `test_chat.py`, `test_claude.py`, `chat.test.tsx` and 3 browser journeys on desktop and phone sizes. The quality of real answers has not been tested |

- Twenty careers so far, with rules for India only. They are in `apps/api/src/vidyora/modules/careers/careers.json`. After editing it, run `scripts/start.ps1` to load the changes.
- Each requirement was read in an official document on 26 December 2026. What we could not confirm is listed on the career's own page. **Facts must be read again at least once a year**; nothing reminds us to do this yet.
- Descriptions of daily work are written by us and labelled that way.
- Each step has a lasting `key` in `careers.json`. **Never change a key once it is published**, because students' progress refers to it.
- Progress is kept for each career, so it is still there if a student changes goal and comes back.
- The roadmap's steps are the same for everyone. Only the AI chat uses a student's subjects, study time and difficulties.
- Not included yet: civil servant and physiotherapist, because their official documents could not be opened. Unofficial coaching sites were not used.
- Some careers show one official way in, not every way. Their pages say so.
- The database refuses a verified fact that has no source, and the backend cannot change facts.

## Phase 3: Learning

| Step | Status | Evidence |
|---|---|---|
| 3.1 Resource library matched to roadmap steps: search, filters, saving | Completed, tested | `test_library.py`, `resource.test.ts` and 2 browser journeys on desktop and phone sizes |
| 3.2 Videos | Not started | Needs a free YouTube key from Google |
| 3.3 PDF reading, notes, progress and uploads | Not started | |

- 42 free resources, in `apps/api/src/vidyora/modules/library/resources.json`. After editing it, run `scripts/start.ps1` to load the changes. It refuses to load if a resource names a roadmap step that does not exist.
- Every link was opened on 26 December 2026. We checked what each page offers, **not every lesson or book inside it**. Nothing reminds us to check the links again yet.
- We only link to resources. Nothing is copied, so each publisher's own licence applies on its own site. We do not show licence names yet.
- Every career has at least one resource. Steps such as registering or a medical test have none, because there is nothing to study.
- Syllabuses and brochures for one year say so in a note, and must be replaced when the next one comes out.
- Some resources are American. Their notes say that rules and examples can differ from India.
- Not included: Khan Academy and the National Testing Agency's practice site, because we could not open them to check.

## AI chat

- **Company and model:** Claude Sonnet 5.6 from Anthropic, chosen for clear teaching. If a safety check wrongly declines a question, Anthropic's own backup model tries once. Only `modules/ai/claude.py` knows about Claude. The company's name is in `modules/ai/gateway.py`; changing it makes VIDYORA ask every student for permission again.
- **Practice mode:** without `AI_API_KEY` in `.env`, answers are samples and nothing is sent anywhere. In production, a missing key switches the AI off instead.
- **Connecting the real AI:** the owner runs `scripts/add-ai-key.ps1`, which asks for the key without showing it and saves it in `.env`. Never put a key in a chat, in code or in `.env.example`.
- **Costs:** 20 messages per student in 24 hours, and `AI_MONTHLY_LIMIT_USD` (5 dollars) for everyone together. The highest possible cost is taken off the budget before each message, which can be up to about 40 cents, so the AI stops a little before the limit. Real costs are in the `ai_spending` table, without names. An answer is estimated to cost about 2 cents, so 5 dollars is about 250 answers. Set a limit at the company too, as a second safety net.
- **Prices are written in `claude.py`.** Update them if Anthropic changes its prices.
- **Privacy:** a student must agree first. The page shows everything the AI is told about them. Name, email, age, city, school and other careers are never added. Each message sends the latest part of the chat again. Students can delete one chat, and turning the AI off deletes all of them.
- **Facts:** the AI may teach subjects from its own knowledge, but for entrance rules, dates, fees and marks it is told to use only our official facts. We show those facts ourselves below the answer. **It can still be wrong**, and nothing checks its sentences automatically.
- **Helpline:** Tele MANAS 14416 was confirmed on Indian government pages on 26 December 2026. Check it at least once a year.
- **Leaving during an answer** does not lose it: VIDYORA finishes and saves it. There is no Stop button yet.
- **Not included yet:** web search, photos and PDFs.
- The automatic tests cannot spend money: backend tests never receive the key, and the browser tests skip themselves if a real AI is connected.

Before students use the real AI:

- Run `scripts/try-ai.ps1` and **read every answer** in the report. It asks 25 questions from `apps/api/evals/questions.py`, including lessons in maths, physics, history and code, sad, unsafe and off-topic ones, and attempts to make the AI ignore its rules. The automatic checks only catch clear mistakes. **Not run yet: it needs the key.**
- Run it again after changing the AI, its rules or the career facts.
- Have the permission text and privacy notice checked with the other legal documents.

## Must be done before real users

- **Limit by network address.** Password tries are limited per email. Limiting by network address needs the hosting setup, because locally everyone appears to be one visitor.
- Terms of use and a privacy notice, written with legal advice, and agreement to them at registration.
- Changing the email address of an account. Today a person must create a new account.
- Backups must also forget deleted people within a stated time. There are no backups yet.
- A real email service. Emails go only to the local test mailbox today.
- Someone could lock a known email out of login for 15 minutes by guessing wrongly on purpose. Resetting the password lifts it.

## Home page

- Follows the layout of the design chosen by the owner: "Edtech Website Design" by Fulcrum Rocks on Dribbble. The words, colours, shapes and code are our own.
- The particles are in `apps/web/src/features/home/`. They stop when off screen, paused, or when a person has asked their device for less motion.
- Gestures: particles part around the mouse or finger, a drag turns the shape, and a quick sideways swipe changes it. The Learn, Build and Evolve buttons do the same for keyboard users.
- The whole website uses a light theme, at the owner's request. Colours and contrast rules: [BLUEPRINT.md](BLUEPRINT.md), design system.
- The account pages have a still drawing beside the form (`features/accounts/road-backdrop.tsx`). The owner asked for no moving particles there.
- The connection check moved from the home page to `/status`.

## How profiles are protected

- The backend uses a restricted database account, `vidyora_app`. It cannot change the database structure or erase the audit record.
- PostgreSQL shows a student only their own profile, goals and lists, even if our code forgets to filter.
- **Every new table with student data must be added to this protection in its migration.** A test lists the protected tables.
- Account tables (`users`, `sessions`, `email_tokens`) cannot use this protection, because they are read before anyone is logged in.

- **Every new table about people must also be added to the data download** (`modules/privacy/service.py`). A test fails if one is forgotten.
- Deleting an account removes the person and everything linked to them. Only nameless records remain, such as "an account was deleted".

## Known limits of the profile

- Familiar names for education levels exist for India only. Other countries see general names. Add more in `apps/web/src/features/onboarding/choices.ts`.
- The questions are in English. Answers can be in any language.
- Age is not asked again, because everyone is an adult for now.

## Not verified

- Only Microsoft Edge has been tested. Safari and Firefox have not.
- Not yet tried with a screen reader. Automated accessibility checks pass on every page.

## Pending

Guardian consent, testing the real AI, the rest of Phase 3, then Phases 4 to 9: see [BLUEPRINT.md](BLUEPRINT.md), section 7.

## Needed from the owner

- Original logo file (SVG or large PNG), saved in `apps/web/public/brand`. If its text is white, also a version made for light backgrounds, or it must sit on a dark panel.
- Legal advice on children's data before anyone under 18 uses VIDYORA.
