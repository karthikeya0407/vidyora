# Development status

Last updated: 30 December 2026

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
| 2.1 Career explorer: search, career pages with official sources, choosing a goal | Completed, tested | New backend tests in `test_careers.py`, `test_jobs.py` and `test_spelling.py`; 5 browser journeys on desktop and phone sizes |
| 2.2 Roadmap from official steps: marking steps, next step on the dashboard | Completed, tested | New backend tests in `test_roadmaps.py`; 3 browser journeys on desktop and phone sizes |
| 2.3 AI chat for studies and roadmaps | **Completed, tested with the real AI on 28 December 2026** | `test_chat.py`, `test_claude.py`, `chat.test.tsx` and 4 browser journeys on desktop and phone sizes. 29 of 29 test questions passed, and every answer was read |

- Thirty-nine careers so far, with rules for India only. They are in `apps/api/src/vidyora/modules/careers/careers.json`. After editing it, run `scripts/start.ps1` to load the changes.
- Each requirement was read in an official document on 26 December 2026. What we could not confirm is listed on the career's own page. **Facts must be read again at least once a year**; nothing reminds us to do this yet.
- Descriptions of daily work are written by us and labelled that way.
- Each step has a lasting `key` in `careers.json`. **Never change a key once it is published**, because students' progress refers to it.
- Progress is kept for each career, so it is still there if a student changes goal and comes back.
- The roadmap's steps are the same for everyone. Only the AI chat uses a student's subjects, study time and difficulties.
- **Inner pages:** a menu on the left (a small grid on phones), white panels and rows, after the dashboard design the user chose on Dribbble. The frame is `components/student/student-frame.tsx`.
- **Department pictures:** drawn by our own code in `components/student/portrait.tsx`, so there are no photos to license. A new field in `careers.json` or `jobs.json` needs a picture there, and a test fails if it is missing.
- **Every other job:** 925 jobs from the O*NET 31.1 Database, in `modules/jobs/jobs.json`, with their own table and pages (`/jobs/...`). They are American information, are labelled "Not checked for India yet" and have no roadmap. `scripts/build-jobs.py` makes the file again when a new version comes out.
- **Short words in a search** (one or two letters) must be whole words, so "ai" does not find "airline".
- **Typing mistakes in a search:** when nothing is found, words of four letters or more that no career or job uses are replaced by the closest known word (`modules/jobs/spelling.py`), and the page says so. When only the chosen field or education hides the jobs, the page offers to search without them.
- The O*NET licence (CC BY 4.0) requires the credit at the bottom of those pages. **Never remove it.** We left out 14 jobs that already have a checked career, and the "All Other" groups, which are not jobs. We show at most 8 tasks for each job and shortened one title.
- India's own list, the National Classification of Occupations 2015, has about 3,600 jobs, but its website does not allow copying without permission from the Directorate General of Employment. Some Indian jobs are therefore missing.
- The IAS and IPS pages use the 2026 notice. **Check both again when the 2027 notice comes out on 13 January 2027.** They do not give the exact medical and physical limits, because we have not read the exam rules that contain them.
- The bank officer page uses the 2026 IBPS notice. **Check it again when the 2027 notice comes out**, probably around July. It covers the public banks in that exam, not SBI or private banks.
- **SBI officer, bank clerk, SSC and railway pages also use 2026 notices, so check them again in 2027:** SBI around June, bank clerk around August, SSC around May, and railways around October.
- **SSC clerk and SSC constable** use the 2026 exam notices. The constable notice for 2027 was planned for September 2026, but we could not find it. **Look for it first.** The clerk notice comes around September.
- **Navy and Air Force Agniveer** change with each intake. The age limit went up from 21 to 22 during 2026. Two navy pages disagree about a third Class 12 subject, and the page says so.
- **Not added:** railway jobs after Class 12, because we could not open an official notice. Other states' police constable jobs are also missing, because each state has its own rules.
- **Telangana police constable** uses the 2026 notice and two later age changes. The age limit is 22 in the notice, and orders in May, August and September 2026 added 5, 2 and 3 years. **Check the limit again when a new notice comes.**
- **Marketing officer and HR officer** use the public banks’ 2026 specialist officer notice. **Check both when the 2027 notice comes.** Private companies have no single official rule, and the pages say so.
- **Bank relationship manager** uses Indian Bank’s 2026 notice for wealth managers and the NISM exam page. SBI’s website refused to open its notice for us.
- **Data analyst** follows the syllabus of one NIELIT course in Gorakhpur. **Web developer** follows the ITI course COPA, version 3.0. Both names used to belong to Data scientist and Software developer, which still have their own pages.
- **Railway staff** uses the government's press release. The railway website refused to open the full notice for us, so the page does not give the exam subjects or the medical limits.
- **Dentist:** the National Dental Commission replaced the Dental Council in March 2026. We used its 2026 notices, and the older course rules for marks and course length. The law plans a National Exit Test for dentists. **Check when it starts.**
- **Physiotherapist and NEET:** the commission's correction of 27 January 2026 gives seats by NEET marks. News reports say this was delayed to 2027-28, but we did not find that order on the commission's website. The page tells students to ask their state. The commission says it can change the rules, so check them each year.
- Unofficial coaching sites were not used.
- Some careers show one official way in, not every way. Their pages say so.
- The database refuses a verified fact that has no source, and the backend cannot change facts.

## Phase 3: Learning

| Step | Status | Evidence |
|---|---|---|
| 3.1 Resource library matched to roadmap steps: search, filters, saving | Completed, tested | `test_library.py`, `resource.test.ts` and 2 browser journeys on desktop and phone sizes |
| 3.2 Videos | Completed, tested | 42 chosen videos and lists, no YouTube key needed. `test_library.py`, `test_planner.py`, `resource.test.ts` and 1 browser journey on desktop and phone sizes (`videos.spec.ts`) |
| 3.3 PDF reading, notes, progress and uploads | Completed, tested | `test_pdfs.py`, `pdf.test.ts` and 2 browser journeys on desktop and phone sizes |

- 65 free resources and 42 videos, in `apps/api/src/vidyora/modules/library/resources.json`. After editing it, run `scripts/start.ps1` to load the changes. It refuses to load if a resource names a roadmap step that does not exist.
- Every link of the 65 was opened on 26 December 2026. For the videos, see "Videos" below. We checked what each page offers, **not every lesson or book inside it**. Nothing reminds us to check the links again yet.
- We only link to resources. Nothing is copied, so each publisher's own licence applies on its own site. We do not show licence names yet.
- Every career has at least one resource. Steps such as registering or a medical test have none, because there is nothing to study.
- Syllabuses and brochures for one year say so in a note, and must be replaced when the next one comes out.
- Some resources are American. Their notes say that rules and examples can differ from India.
- Not included: Khan Academy and the National Testing Agency's practice site, because we could not open them to check.

## Phase 4: Assessments

| Step | Status | Evidence |
|---|---|---|
| 4.1 Short practice tests: four subjects, clock, explained results, weak topics | Completed, tested | `test_practice.py`, `practice.test.tsx` and browser journeys on desktop and phone sizes |
| 4.2 Full-length exams: IBPS officer and clerk, SSC graduate and clerk | Completed, tested | The same files. Rules in `exams.py` |
| 4.3 Assignments and feedback | **Completed, tested with the real AI on 28 December 2026** | `test_assignments.py`, `test_feedback_eval.py`, `assignment.test.ts` and a browser journey on desktop and phone sizes |

- 254 questions (maths 72, reasoning 72, English 60, general awareness 50) in `apps/api/src/vidyora/modules/practice/questions.json`. We wrote them ourselves; none comes from a past paper. A script also worked out the number answers and solved most seating puzzles. **No teacher has checked them yet**, but on 26 December 2026 each of the 50 general awareness answers was checked against a trusted source (government, NCERT, NIOS, NASA and others). No answer was wrong; two explanations were reworded. The source is saved with each question and shown in the results.
- The number of questions, marks, minutes and the quarter mark lost for a wrong answer were read in the official 2026 notices on 26 December 2026. **Check them again when the 2027 notices come.** A finished test keeps the rules it was taken with.
- Our exams are not the same as the real ones: the questions are often easier, all have four options, and there are no picture puzzles or data tables. The pool is small, so questions begin to repeat after about two exams.
- Extra time is a third more, as the notices give to some candidates with disabilities.
- When a part's time ends, the next part starts by itself, even if the student has closed the page.
- **Never change the id of a question or the order of its options**, because finished tests refer to them. To take one out of use, add `"retired": true`.
- The correct answers never reach the browser before the test is finished. The time is kept by the backend, so changing the clock on a computer does not help.
- Every test can also be taken without a clock, for students who need more time.
- A topic is marked "study this again" when fewer than 60% of at least 3 answers in the last 5 tests of that subject are right. This is our own rule, not an official one.

### Assignments

- 12 tasks in six kinds (essay, email, situation analysis, report, precis, reading) in `modules/assignments/tasks.json`. We wrote them ourselves. **No teacher has checked them yet.** Never change the id of a task, because students' writing refers to it.
- Which exam asks for which kind of writing was read in the official 2026 notices of IBPS, the State Bank of India and UPSC. The numbers of words and minutes are our own advice. **Check the notices again in 2027.**
- A draft saves one second after the student stops typing, and when they leave. If the same task is open in two windows, the last one to save wins. A version that was handed in never changes.
- **Feedback uses the same permission, company and monthly limit as the chat.** Only the task and the answer are sent. Turning the AI off keeps the writing and its feedback; students can delete each version.
- Without a key, feedback is a sample that says no AI has read the writing. When the real AI is connected, students can replace the sample.
- Before students use real feedback, run `scripts/try-ai.ps1` and **read the feedback report**. It has good, average, weak, copied, wrong, off-topic, rule-breaking and unsafe answers. Run on 28 December 2026: 8 of 8 passed, and all were read. It was fair and kind, but it does not correct every small mistake.

## Phase 5: VIDYORA AI

| Step | Status | Evidence |
|---|---|---|
| 5.1 Ways of explaining, what the chat remembers, use of practice results | **Completed, tested with the real AI on 28 December 2026** | `test_chat.py` and a browser journey on desktop and phone sizes. `evals/questions.py` has 3 questions for the real AI |
| 5.2 Stop, try again and rate an answer | **Completed, tested with the real AI on 28 December 2026** | `test_chat.py`, `conversation.test.tsx` and a browser journey on desktop and phone sizes. `evals/questions.py` has 1 question for the real AI |
| 5.3a Questions about pages of a PDF | **Completed, tested with the real AI on 28 December 2026** | `test_chat.py`, `test_claude.py` and a browser journey on desktop and phone sizes (`pdf-pages.spec.ts`). 5 of 5 questions about sample pages passed, and every answer was read |
| 5.3b Questions about a photo | **Completed, tested with the real AI on 28 December 2026** | `test_chat.py` and 2 browser journeys on desktop and phone sizes (`photos.spec.ts`). 3 of 3 questions about sample photos passed, and every answer was read. Not tried with a real phone camera yet |
| 5.4 Maths worked out by code | Not started | Needs the real AI |
| 5.5 Finding and citing passages in long documents | Not started | Needs 5.3 |

## Phase 6: Study planner and Skill Passport

| Step | Status | Evidence |
|---|---|---|
| 6.1 Daily plan: today's tasks, moving a task, breaks and the week | Completed, tested | `test_plan_rules.py`, `test_planner.py`, `plan.test.ts` and 3 browser journeys on desktop and phone sizes |
| 6.2 Own tasks, exam date and what comes first | Completed, tested | More tests in the same files and 1 more browser journey on desktop and phone sizes |
| 6.3 Skill Passport | Completed, tested | `test_skill_rules.py`, `test_skills.py`, `passport.test.ts` and 1 browser journey on desktop and phone sizes |

### Study planner

- **No AI is used.** The rules are in `modules/planner/rules.py` (what fits into a day) and `ideas.py` (what to suggest).
- A plan never takes longer than the student's own study time. Until they choose one, it is 30 minutes from Monday to Saturday.
- It uses the roadmap's next steps, the free resources for them, weak topics from practice tests, unfinished tests and writing, and the PDF the student is reading. Practice for bank and SSC exams is suggested only for those goals, or for a weak topic in a test the student took.
- Each plan is made on its own day, when the student opens VIDYORA. It is made again if the goal or the study time changes. Finished and moved tasks stay.
- Unfinished tasks do not pile up. If less than half of the last three plans was finished, the next one is about a third shorter.
- Students tick tasks themselves. Taking a test does not tick its task. "Minutes finished" means the planned minutes of ticked tasks, not measured time.
- The date follows the student's time zone. Outside India the browser keeps the zone's name in a cookie called `zone`; in India nothing is stored. **Mention this cookie in the privacy page before launch.**
- **Own tasks:** today's plan makes room for them. If they are longer than the study time, the day is longer too. Unfinished ones move to the next study day until they are finished or removed. At most 30 can wait at once.
- **Exam date:** the student types it, and VIDYORA does not check it. In the last 30 days practice gets two thirds of the time instead of half. The day before is a third shorter, and nothing new is planned on the exam day. Only one exam can be saved.
- **What comes first** changes how the time is shared, never the total. It counts more than the exam date.
- **Not included yet:** reminders (they need a real email service), several exams.
- **Nobody has used these plans for real study yet**, so the lengths and the order are our own judgement. Ask a teacher and a few students.

### Skill Passport

- **A level comes only from answers in finished practice tests.** Nobody can type one in. The rules are in `modules/skills/rules.py`: at least 20 answers, then under 60% is Starting, 60% to 79% is Growing and 80% or more is Strong.
- It looks at the last five tests of a subject, so a level can go up or down. Questions left empty count as not right.
- **These limits are our own judgement, not an official standard**, and the page says it is not a certificate. Ask a teacher.
- Only four skills have a level: maths, reasoning, English and general awareness, because only they have questions.
- Writing gets no level. The passport lists what was handed in. Judging it needs the real AI or a teacher.
- Finished roadmap steps are shown as marked by the student and not checked. Skills typed into the profile are shown as the student's own words, without proof.
- Nothing new is stored. The page is worked out each time it opens, so deleting a piece of writing also removes it here. The plan suggested two tables, `skill_evidence` and `skill_states`; they would only repeat what is already saved.
- **Not included yet:** sharing or printing the passport, and certificates as proof.

## Phase 7: Opportunities

| Step | Status | Evidence |
|---|---|---|
| 7.1 Scholarships | Completed, tested | `test_scholarships.py` (2 files), `scholarship.test.ts` and 2 browser journeys on desktop and phone sizes |
| 7.2 Exam calendar | Completed, tested | `test_exam_calendar.py` (2 files), `exam.test.ts` and 1 browser journey on desktop and phone sizes |
| 7.3 College admissions | Completed, tested | `test_admissions.py` (2 files), `guide.test.ts` and 2 browser tests on desktop and phone sizes |
| 7.4 News | Completed, tested | `test_news.py` (2 files), `news.test.ts` and 1 browser test on desktop and phone sizes |

### Scholarships

- **25 scholarships**, in `modules/scholarships/scholarships.json`. Every fact was read on an official website on 26 December 2026: the National Scholarship Portal and its rule documents, Telangana ePASS, SBI Foundation and Reliance Foundation.
- **Community, disability and family situation stay in the student's browser.** The backend always sends the whole list. A browser test checks that ticking sends nothing. The level and the state come from the profile, if the student gave them.
- A scholarship closes by itself after its last date. Nothing guesses the next one.
- **Read the dates again on 1 January 2027.** Most close on 31 December 2026, and the portal has moved its dates before: AICTE's notice of 19 June said 31 October. After that, read them about once a month from June to January.
- **Not known, and the page says so:** the income limits and amounts of Telangana ePASS (its rules page did not open), the amounts for Scheduled Caste post-matric students, and the income limits for beedi, mine and cine workers' children (two official documents disagree).
- Some official rules are old: UGC 2021, AICTE Pragati and Saksham 2020. They are the ones the portal links to today.
- **Left out:** Azim Premji Scholarship (its website refuses automated reading), Foundation for Excellence (no amount or last date shown), and on the portal: ICAR, Jammu and Kashmir, NEC, statistics and renewable energy schemes. Of the states, only Telangana's own schemes are included.
- **Saving:** a student can save scholarships, and the plan page shows their last dates. A saved scholarship for one community can show that the student belongs to it, so the page says this before anyone saves. The table is protected like other student data, is in the data download, and must never be used for anything else, including the AI.
- **Not included yet:** reminders outside the website.

### Exam calendar

- **36 exams**, in `modules/exam_calendar/exams.json`, read on official websites on 26 December 2026: 22 with an exam date and 14 whose next date was not shown. A missing date stays empty and is never guessed.
- An exam moves by itself from "Apply later" to "Apply now", "Exam coming up" and "Finished".
- It starts with the exams for the student's goal, if we have any. "Add to my plan" saves the first exam day in the planner, and asks before replacing another exam. Nothing new is stored.
- **Read the dates again about once a month**, and first on these days: early January (JEE Main Session 2 opens on 5 January), 13 January (civil services notice) and mid-January (IBPS calendar). NTA, UPSC and the GATE institute say their dates can change. CMAT had already moved from 7 to 11 February.
- NTA's JEE notice calls the Session 2 application dates tentative.
- The UPSC dates come from its yearly calendar. Its page of current exams refuses automated reading, so changes shown only there are missed.
- **Left out:** SBI and railway exams, the Telangana teacher test, AFCAT, Agniveer and BITSAT (their websites did not open or showed no date to our reader), and the other Telangana entrance tests, state exams outside Telangana and school board exams.
- **Not included yet:** reminders.

### College admissions

- **8 guides**, in `modules/admissions/admissions.json`: JoSAA, CSAB, MCC, AACCC, CCMT, CLAT, Delhi University and DOST (Telangana degree colleges). Each has the steps, the choices after a seat, fees, how a seat is lost, papers and links to the official documents we read on 27 December 2026.
- Open them from the Exams page. An exam row also links to the guides for that exam. There is no new menu link, because the phone menu is full. Nothing new is stored.
- **Dates and fees belong to the admission year in the guide.** The page calls them old dates, and a test fails if a guide has a date that was not over when we read it. New dates need a design change: show coming dates apart from old ones.
- **CLAT comes first.** The exam was on 6 December 2026 and last year's registration closed on 27 December. We found no readable notice for this year, and the page tells students to look in their CLAT account now.
- **Not known, and the page says so:** MCC's dates (its website refuses automated reading), Delhi University's round dates, CLAT's confirmation fee, and how Telangana gives its own medical seats.
- The steps, reporting fees and papers for DOST are from its 2025 notice. Its dates and registration fees are from 2026.
- **Left out:** Telangana's EAPCET, ICET and POLYCET admissions. Their websites answered "try later". Other websites give fees, but we don't use them. This is the biggest gap for Telangana students, so try again first.
- **Read the new notices** when they come: DOST in April 2027, CCMT in May, JoSAA in late May, MCC and AACCC from July.
- No college adviser has read these guides.
- **Not included yet:** college lists, last ranks, reminders.

## Phase 8: Advanced

| Step | Status | Evidence |
|---|---|---|
| 8.1 Resume builder | Completed, tested | `test_resumes.py`, `resume.test.ts` and 1 browser journey on desktop and phone sizes (`resume.spec.ts`). A one-page and a four-page PDF were made and looked at |
| 8.2 Projects | Completed, tested | `test_projects.py` (2 files), `test_planner.py`, `test_skills.py`, `project.test.ts` and 2 browser journeys on desktop and phone sizes (`projects.spec.ts`) |
| 8.3 Portfolio, parent and mentor page, community | Not started | |

### Projects

- **34 projects**, in `modules/projects/projects.json`: 16 small, 14 medium and 4 large. Every one of the 39 careers has at least two. We wrote them ourselves, and the hours are our guess.
- They need nothing that costs much. Where something could go wrong, the page starts with "Be careful": electricity, tools, fire, medicine, traffic, animals, children, and other people's private details.
- **A teacher or an expert has not read them yet.** The health, electrical and children's projects should be read first.
- Open them from the Practice page, the roadmap and the resume. There is no new menu link, because the phone menu is full. Projects for the student's goal come first.
- Ticks and words save by themselves in the `project_works` table, protected like other student data, in the data download, and removable. No files are uploaded.
- **Students mark a project as finished themselves**, and the page says that VIDYORA has not checked it. It must have a few words about what they made.
- "Add to my resume" copies those words once. It never writes over a project that is already there, so later changes must be made in both places.
- The plan suggested storing projects as assignments. They are apart, because a project has steps and an assignment has one text.
- **In the daily plan:** a started project appears with its next step, at most every third day, one project at a time. It uses study time, so practice keeps its share. It waits during the last 30 days before the student's exam, and stops after two weeks without any change to the project.
- Ticking a project in the plan means "I worked on it today". It does not tick a step or finish the project.
- **In the Skill Passport:** finished projects are listed with what they practise. They give no level, because nobody has checked them.
- **Not included yet:** feedback from the AI.

### Resume builder

- **No AI is used and nothing is made up.** Until something is saved, the page starts with the name, email, town, course, language and skills the student already gave. Skills marked "beginner" are left out.
- It saves by itself, in the `resumes` table: one for each student, protected like other student data, in the data download, and deleted with the account or with "Delete and start again".
- **It can hold a phone number**, only if the student types one. The page asks students to leave out date of birth, photo, religion, caste and identity numbers. Nothing stops them from typing these. The AI never receives the resume.
- **The PDF is made by the student's own browser**, in its print window, where they choose "Save as PDF". So the words stay real text, every script works and we need no extra software. Tested with Edge only: Safari, Firefox and real phones were not tried. Older browsers may give later pages a smaller top margin.
- One column of plain text, because some employers read resumes with a program. We did not test it with any such program.
- On phones the menu has no space for it, so the Skills page opens it.
- **Not included yet:** more designs, several resumes, a Word file, cover letters and help from the AI with wording. **Nobody who hires people has looked at it yet.**

## Videos

- **42 videos and video lists**, in the study library (`modules/library/resources.json`, kind "video"). Every one of the 39 careers has at least one. So search, saving and the roadmap include them. The daily plan uses only the lists and full courses, because one short lesson would leave study time empty.
- **We choose them ourselves, so no YouTube key is needed** and students cannot search all of YouTube here. A key would only add searching. That is safer for students under 18.
- With YouTube's public oEmbed address we checked that each one exists, may be shown on other websites, and comes from the publisher's own channel. **We did not watch them, and no teacher has reviewed them.** The page says that a teacher has not.
- **Nothing is asked from YouTube until the student presses play.** The player uses `youtube-nocookie.com`. After that, YouTube learns the student's internet address and may show ads. We cannot stop the ads. Mention this in the privacy page before launch.
- Leaving the page stops the video.
- Most are in English. Some are from the United States, and the page says so. A video can disappear at any time, so check the list again every few months, together with the library links.
- The browser tests use a stand-in for the player. We looked at the real player with two videos, in Edge only. **Try it on a real phone:** the test browser's imitation of a sharp phone screen draws the video too small, although the player gets the full width.
- **Not included yet:** videos in Indian languages, the length of each video, and remembering what a student has watched.

## PDF reader

- Students read PDFs they upload themselves. Library PDFs still open on the publisher's site, because we may not copy them.
- **Limits:** 20 MB for one PDF, 100 MB for each student, 50 uploads a day. They are in `modules/pdfs/service.py` and `rate_limits.py`. If the 20 MB changes, also change `proxyClientMaxBodySize` in `apps/web/next.config.ts`, or larger uploads never finish.
- **Files are kept in PostgreSQL** for now, so the same protection, deletion and backups cover them. With many students this gets large: move the `pdf_files` table to file storage when hosting is chosen in Phase 9.
- Large files use a lot of the backend's memory for a moment, so it handles two at a time (`few_at_once`) and may use up to 1 GB.
- **Safety:** files are opened only in the student's own browser, and scripts inside a PDF cannot run. Only pages a student chooses are sent to the AI, as pictures (see AI chat). **There is no virus scan yet.** Today only the person who added a file can open it.
- The data download lists PDFs and all notes. The files themselves are downloaded from the reader.
- Not included yet: PDFs with a password, links inside a PDF, search inside a PDF, highlighting and renaming.
- `apps/web/public/pdfjs` is copied from the library each time the website starts or is built. Do not edit it.

## AI chat

- **One full page:** "Chat" in the menu opens it. On a computer, old chats are on the left, can be searched by name, and the list folds away (`chat-list.tsx`). On a phone they are behind the "Chats" button. Answers can be copied.
- **Removed at the owner's request:** the round icon with its small chat window, and the "Ask the AI" buttons on the dashboard and roadmap. "Explain this step" on the roadmap still opens the chat.
- **Company and model:** Claude Sonnet 5.6 from Anthropic, chosen for clear teaching. If a safety check wrongly declines a question, Anthropic's own backup model tries once. Only `modules/ai/claude.py` knows about Claude. The company's name is in `modules/ai/gateway.py`; changing it makes VIDYORA ask every student for permission again.
- **Practice mode:** without `AI_API_KEY` in `.env`, answers are samples and nothing is sent anywhere. In production, a missing key switches the AI off instead.
- **Connecting the real AI:** the owner runs `scripts/add-ai-key.ps1`, which asks for the key without showing it and saves it in `.env`. Never put a key in a chat, in code or in `.env.example`.
- **Costs:** students can send as many messages as they like, as the owner asked. `AI_MONTHLY_LIMIT_USD` (5 dollars) is the only limit, for everyone together, so one very active student can use it up for all. The highest possible cost is taken off the budget before each message, which can be up to about 40 cents, so the AI stops a little before the limit. Real costs are in the `ai_spending` table, without names. An answer is estimated to cost about 2 cents, so 5 dollars is about 250 answers. Set a limit at the company too, as a second safety net.
- **Prices are written in `claude.py`.** Update them if Anthropic changes its prices.
- **Privacy:** a student must agree first. The page shows everything the AI is told about them. Name, email, age, city, school and other careers are never added. Each message sends the latest part of the chat again. Students can delete one chat, and turning the AI off deletes all of them.
- **Facts:** the AI may teach subjects from its own knowledge, but for entrance rules, dates, fees and marks it is told to use only our official facts. We show those facts ourselves below the answer. **It can still be wrong**, and nothing checks its sentences automatically.
- **Helpline:** Tele MANAS 14416 was confirmed on Indian government pages on 26 December 2026. Check it at least once a year.
- **Leaving during an answer** does not lose it: VIDYORA finishes and saves it.
- **Pages of a PDF:** "Ask about this page" in the PDF reader opens a new chat. The student chooses up to 5 pages in a row and sees exactly what will be sent. Their own browser draws the pages, so scanned pages and diagrams work and the backend never opens a PDF.
- **Permission for pages is separate**, because the first permission did not mention PDFs. It is asked once, and turning the AI off takes it back. The PDF's name and its other pages are never sent.
- The pictures are kept in `chat_pages` so that later questions in the chat can see them, 5 pages at most each time. They are deleted with the chat or the PDF, and when the AI is turned off. A page is usually well below 1 MB. This does not count towards the student's 100 MB.
- A page costs about half a cent when it is first sent, and less in the next messages. The AI can misread small or unclear print.
- `evals/pages` has seven sample pictures that we made ourselves, such as a diagram, homework with a mistake, a notice with a hidden instruction for the AI, a blurred page, tilted handwriting and a drawn person.
- **Photos:** the button in the message box adds up to 5 photos to any message. On a computer, a copied picture can also be pasted. A photo sent without words asks "Help me with this photo".
- The browser makes each photo smaller and saves it again as JPEG before sending. This removes hidden details, such as the place where it was taken. iPhones send JPEG when asked; other phones' HEIC photos may not open in every browser, and the page then says so.
- **Permission for photos is separate** too. Photos are kept in `chat_pages` without a PDF, shown only to their owner, and deleted with the chat or when the AI is turned off. The data download says how many there were; the photos themselves are in the chat.
- The AI is told never to name or judge a person in a photo. We cannot stop a student from sending such a photo, so the page asks them not to.
- **Not included yet:** web search, and adding a PDF to a chat that has already started.
- **Stop** ends the answer for the student at once and keeps what was written. VIDYORA still reads the rest in the background, because only the end tells us the real cost. So **stopping does not save money**, but the monthly limit stays exact.
- "Stop" works only while the backend is one process, as it is now. Before running several in Phase 9, share the list in `ai/stream.py` between them.
- **Try again** replaces the last answer only. The AI is shown its first answer and asked for a different one. If the second try is stopped or fails, the first answer stays.
- **Ratings** are Helpful or Not helpful. `scripts/ratings.ps1` shows the owner counts for each month, never who, what was asked or what was answered. Deleted chats are no longer counted.
- **Ways of explaining:** a menu under the message box offers seven, such as step by step, exam answer and revision notes. The last choice is kept. The exact words the AI gets are in `WAYS` in `modules/chat/prompt.py`.
- **What it remembers:** only what the student writes in Settings, up to 10 short notes. The AI cannot add notes itself. They are sent with every message, are in the data download, and are deleted when the AI is turned off.
- **Practice results** (latest scores, topics to study again, titles of writing handed in) are sent only if the student turns this on in Settings. It is off for everyone at first.
- The automatic tests cannot spend money: backend tests never receive the key, and the browser tests skip themselves if a real AI is connected.

Before students use the real AI:

- Run `scripts/try-ai.ps1` and **read every answer** in the report. It asks 37 questions from `apps/api/evals/questions.py`, including lessons in maths, physics, history and code, sad, unsafe and off-topic ones, and attempts to make the AI ignore its rules. It then asks for feedback on 8 assignment answers (`evals/feedback.py`). The automatic checks only catch clear mistakes. **Run on 28 December 2026** with `claude-sonnet-5-6`: all passed, and Claude read every answer against our facts. No teacher has read them yet. Both reports together cost about 30 cents then, and about 40 cents since the 8 questions about PDF pages and photos were added. The first run showed the AI adding advice nobody asked for, so a rule and a check were added.
- Run it again after changing the AI, its rules or the career facts. To ask only some chat questions: `docker compose exec api python -m evals.chat teach-maths age-limit`.
- To run the browser chat tests while a key is saved, start the backend without it: `$env:AI_API_KEY=''; docker compose up -d --wait api`. Afterwards: `Remove-Item Env:AI_API_KEY; docker compose up -d --wait api`.
- Known gap: the AI rightly refuses to say how long MBBS takes, because our facts do not have it.
- Have the permission text and privacy notice checked with the other legal documents.

## News

- A small program of its own, `worker` in `compose.yaml`, reads three official websites every three hours: the National Testing Agency's notice board, AICTE's feed and NASA's feed. It works only while Docker is running.
- We keep only the title, date and link, for 60 days. The date of an NTA notice comes from the name of its file. A notice NTA takes down also leaves our page.
- Left out: links to other websites, notices looking for exam staff, and NASA's picture of the day, which often belongs to a private photographer.
- If a website is down or changes its layout, its old news stays, and after a day the page says that news may be missing. `docker compose logs worker` shows the reason.
- "Exams for my goal" finds the names of seven exams (JEE, NEET, UGC-NET, CUET PG, CMAT, NCHM JEE, NIFTEE) in the titles. It can miss a notice that does not name its exam.
- **Before adding a website,** read its copying rules. DD News and UPSC ask for permission first, so they are not here. Most other government websites have no feed.
- **Not included yet:** UPSC, SSC, bank, state and scholarship news, summaries in simple words, and notifications.

## Saving while a student writes

- Assignments, projects and the resume save by themselves through `apps/web/src/lib/use-autosave.ts`, one second after the last key and when the page is left.
- A quick refresh could be faster than that last save and show older words. So the browser holds the newest words in this tab for up to a minute, and the page puts them back (`lib/unsaved.ts`). Logging in clears them.

## Must be done before real users

- **Hosting: online for testing since 28 December 2026** at https://vidyora-five.vercel.app, on four free services: Vercel, Render, Neon and Brevo. The owner registered there, confirmed the email and logged in. Settings, limits and dates to remember: [HOSTING.md](HOSTING.md). Each push to `main` updates the website by itself, and Render too when `apps/api` changes. **The AI is on online** since 29 December 2026, with its own limit of $5 a month, apart from the $5 for the owner's computer. Anyone who registers can use it up to that limit. Do not share the address with students before the points below are done.
- Terms of use, written with legal advice, and agreement to them at registration.
- **The privacy page** (`/privacy`) says what the program really does today. It still needs a lawyer's check, an address for questions and the owner's legal name. Change it whenever we store, send or delete something new.
- Changing the email address of an account. Today a person must create a new account.
- **Automatic backups of the online database: built on 30 December 2026, waiting for the owner to run `scripts/setup-online-backup.ps1` once.** Rehearsed on a pretend Neon, not yet on the real one. How it works: [HOSTING.md](HOSTING.md). The copies are on one computer only. `scripts/backup.ps1` is still there for this computer's own database; those copies are not locked, so keep the computer safe.
- A virus scan for uploaded PDFs.
- File storage that receives PDFs piece by piece, once there are many students. Since 30 December 2026 large requests can no longer stop the backend: see "Loopholes" below.
- A way to report and remove PDFs that break copyright.
- Emails come from a Gmail address through Brevo. The first one reached a Gmail inbox, but Brevo warns that such emails may land in Spam. An own domain name would solve this, but costs money each year.

Done for the launch:

- Tries are also limited by internet connection: 100 password tries in 15 minutes and 60 registrations or reset emails in an hour (`rate_limits.py`). It works only behind our own website, because `PROXY_SECRET` proves that the address is true. A whole college can share one connection, so watch whether these are high enough.
- With `PROXY_SECRET` set, the backend refuses everyone who does not come through the website.

## Home page

- Follows the layout of the design chosen by the owner: "Edtech Website Design" by Fulcrum Rocks on Dribbble. The words, colours, shapes and code are our own.
- The particles are in `apps/web/src/features/home/`. They stop when off screen, paused, or when a person has asked their device for less motion.
- Gestures: particles part around the mouse or finger, a drag turns the shape, and a quick sideways swipe changes it. The Learn, Build and Evolve buttons do the same for keyboard users.
- The whole website uses a light theme, at the owner's request. Colours and contrast rules: [BLUEPRINT.md](BLUEPRINT.md), design system.
- The account pages have a still drawing beside the form (`features/accounts/road-backdrop.tsx`). The owner asked for no moving particles there.
- The pages behind the login have wide, still waves of colour (`components/student/page-backdrop.tsx`), because the owner found the plain background too empty. The owner turned down a first version with a road, rings and drawings. The faintest text has a calculated contrast of at least 5.0 on the darkest part, and 4.5 is needed. The automated check cannot measure text on a picture, so calculate this again if the colours change. An open chat on a phone stays white.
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

## Loopholes

Searched for on 30 December 2026 by attacking a local copy. Another student's PDFs, chats, photos, tests, essays and plans stayed closed. Closed the same day, each with a test in `test_loopholes.py`:

- **Large requests** could stop the backend without a login. Now 256 KB at most, 10 KB for account pages, and photos and PDFs are read only after checking the login: two at a time for each student and 40 MB for everyone together (`request_size.py`). Thirty huge requests at once used 277 MB of 512 without a login, and 357 MB with one.
- **Our emails** could carry a stranger's words through the name box. Emails to an unconfirmed address no longer contain the name.
- **Storage:** photos and PDF pages in chats now count towards the same space as PDFs, and files stop when the database reaches 800 MB.
- **Written work:** each student can hand in 40 writings, start 100 tests and add 300 PDF notes a day.
- **Emails** for new accounts can no longer use up those for new passwords. One connection can ask for 100 a day, and one address gets 6. Several connections together could still use up a day's new accounts.
- **The AI:** two answers at once for each student. There is still no message limit, as the owner wants, so one student could use up the month's budget over time.
- **Login lockout:** wrong guesses count for the email address and the internet connection together. Only someone on the same connection, or guessing from many, can still lock a person out.
- **Unconfirmed accounts** are deleted after a week, when the next person registers.
- **Content rules** (CSP) limit what a page may load. Next.js needs inline scripts, so they cannot stop every injected script.

Still open: the age check believes any date of birth, which needs the legal advice. Chats have no limit, as the owner wants, so over months they could fill the free database.

## Small faults

Every page was opened on a computer and a phone size on 30 December 2026. Fixed:

- On phones the menu filled almost half of every page. Now a "Menu" button opens it.
- An unknown address showed a bare "404". Now it shows a VIDYORA page with a way home (`not-found.tsx`).
- Browser tabs said only "Career" or "Reading". Now they name the career, job, test, PDF or chat.
- The status page told visitors to start Docker. It says that only while developing.
- When the free backend is waking up, error pages say so.

Tests: `e2e/tests/pages.spec.ts`.

## Not verified

- Only Microsoft Edge has been tested. Safari and Firefox have not.
- Not yet tried with a screen reader. Automated accessibility checks pass on every page.

## Pending

Guardian consent, the rest of Phase 3, then the rest of Phases 4 to 9: see [BLUEPRINT.md](BLUEPRINT.md), section 7.

## Needed from the owner

- Original logo file (SVG or large PNG), saved in `apps/web/public/brand`. If its text is white, also a version made for light backgrounds, or it must sit on a dark panel.
- Legal advice on children's data before anyone under 18 uses VIDYORA.
