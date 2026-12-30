# Putting VIDYORA online for free

The owner wants free hosting only. Limits below were read on the companies' own pages on 28 December 2026, unless a line says otherwise. Free plans change, so check them again before signing up. **VIDYORA is online for testing since that day.**

## What is online

- Website: Vercel project `vidyora`, folder `apps/web`, region Singapore, https://vidyora-five.vercel.app
- Backend: Render service `vidyora-api`, Docker, folder `apps/api`, free plan, Singapore, https://vidyora-api-a4x5.onrender.com. It answers only the website.
- Database: Neon, Singapore.
- Emails: Brevo, sent from VIDYORA's own Gmail address.
- After changing a setting on Vercel, redeploy the website. It reads `API_INTERNAL_URL` only while it is built.

Seen on the live services:

- **The backend can take much longer to wake than Render says.** On 29 December 2026 it was asleep and needed at least 13 minutes (10:13 to 10:26). VIDYORA's own start took seconds, and Render's status page named no problem for that day. Later that day it woke in 39 seconds. Until it wakes, visitors may see "VIDYORA could not be reached".
- **AICTE's website refuses Render** (error 403), so its news is missing online. It works from the owner's computer. We do not go around the block.

Dates and settings to remember:

- **Vercel asks for an authenticator app by 20 January 2027.**
- **The Brevo key `vidyora-render` ends on 28 December 2027, or after 90 days without use.** Then emails stop until a new key is saved on Render as `BREVO_API_KEY`.
- In Brevo, keep the blocking of unknown IP addresses **off** for API keys. Free Render has no fixed address, so emails would stop.

## The free services

| Part | Company | Free limit that matters |
|---|---|---|
| Website | [Vercel Hobby](https://vercel.com/docs/plans/hobby) | 100 GB of traffic a month. [Personal or non-commercial use only](https://vercel.com/legal/terms) |
| Backend | [Render free](https://render.com/docs/free), Singapore | 512 MB of memory, a tenth of a processor. **Sleeps after 15 minutes without visitors** |
| Database | [Neon free](https://neon.com/pricing), Singapore | 1 GB of space, no card needed. Also sleeps, but wakes quickly |
| Emails | [Brevo free](https://www.brevo.com/features/email-api/) | 300 emails a day, no card needed (from search results, not read on the page) |

- The address would be free too, such as `something.vercel.app`. An own name such as `vidyora.in` costs money each year.
- The AI is separate: it still uses the owner's Claude credit, up to `AI_MONTHLY_LIMIT_USD`.

## What free hosting means for students

- **The first visitor after a quiet time waits about a minute or longer.** In our rehearsal the backend alone needed 34 seconds, and Render needs time as well.
- It suits a small group trying VIDYORA, not a whole college at once. 12 logins in the same second took 4 to 10 seconds.
- PDFs must be small: 4 MB each and 20 MB for each student. About 40 students with full space would fill the database.
- If VIDYORA earns money, or shows ads, Vercel's free plan no longer fits.
- No company promises that a free service stays online.

## Not chosen

- **Oracle Always Free:** a whole server that never sleeps, with [2 processors and 12 GB](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm). But idle servers can be taken back, free servers are reported to be often sold out, and we would have to look after the server ourselves. Best second choice.
- **Render's free database:** deleted after 30 days.
- **Supabase free:** pauses after a week without use, and has half the space of Neon.
- **Resend for emails:** needs an own domain name.
- **Fly.io:** the free credit without a card lasts 7 days.
- **Koyeb:** its page could not be read.

## Settings

`scripts/prepare-online-database.ps1` writes most of these into `.env.online` on the owner's computer, with new random secrets. Git ignores that file. `PUBLIC_URL`, the Brevo settings and the AI key are added later.

Type these on the companies' own pages. Never put them in the code, on GitHub or in a chat.

Backend (Render, Docker, folder `apps/api`, health check `/health/live`):

| Setting | Value |
|---|---|
| `ENVIRONMENT` | `production` |
| `PUBLIC_URL` | the website's address, now `https://vidyora-five.vercel.app` |
| `POSTGRES_HOST`, `POSTGRES_DB` | from Neon, the direct address and not the "pooled" one |
| `POSTGRES_USER` | `vidyora_app`, never Neon's main account |
| `POSTGRES_PASSWORD` | the password chosen as `APP_DB_PASSWORD` when preparing the database |
| `POSTGRES_SSLMODE`, `PGSSLROOTCERT` | `verify-full`, `/etc/ssl/certs/ca-certificates.crt`. The backend then talks only to the real Neon |
| `PROXY_SECRET` | a long random text, the same one on Vercel |
| `BREVO_API_KEY`, `MAIL_FROM` | from Brevo |
| `AI_API_KEY`, `AI_MONTHLY_LIMIT_USD` | optional. Without a key the AI is off. Without a limit it is $5. Online now: a key, and no limit setting |
| `PDF_LARGEST_MB`, `PDF_SPACE_MB` | `4`, `20` |
| `FILES_UNTIL_MB` | optional, 800. No more PDFs and photos once the database is this large, so written work can always be saved |
| `EMAILS_A_DAY` | optional, 300, what Brevo sends for free. New accounts get 60% of them and new passwords 25% |
| `NEWS_IN_BACKEND` | `true` |
| `LIGHT_PASSWORDS` | `true` |

Website (Vercel, folder `apps/web`): `API_INTERNAL_URL` (Render's address) and `PROXY_SECRET`.

The backend refuses to start in production if the address is not `https`, emails cannot be sent, the secret is short or the database connection is not encrypted.

The database must be prepared before the first start and after every update that changes it. Run this on the owner's computer, so that Neon's main password never reaches Render:

```powershell
.\scripts\prepare-online-database.ps1
```

It asks for Neon's connection string without showing or saving it, creates the tables and the restricted account, loads the careers, jobs and study resources, and checks that the restricted account sees no student without a login. Running it again keeps the same secrets.

## Daily backups of the online database

Neon's free plan can only go back 6 hours and has no scheduled backups, so the owner's computer makes its own copies. Set it up once, with Docker Desktop open:

```powershell
.\scripts\setup-online-backup.ps1
```

It asks for Neon's connection string (hidden, never saved) and a new backup password. **Write that password on paper. Without it nobody can open the copies.** It then makes the account `vidyora_backup` at Neon, takes a first copy and adds the Windows task "VIDYORA online backup", every day at 20:00 or when the computer is next used.

- Each copy is restored into an empty database in memory and counted, then locked and saved in `backups\online`. Copies are removed after 29 days, so none is older than the 30 days the privacy page promises, unless the computer stays off.
- `vidyora_backup` can read every row but cannot change, delete or create anything. Its password is in `backups\online\settings.xml`, locked to the owner's Windows account.
- The computer can lock copies but not open them. A stolen copy is useless without the backup password.
- If a backup fails, a window says so. The last result is in `backups\online\last-result.txt`.
- Run one now: `.\scripts\backup-online.ps1`. Stop the daily task: `Unregister-ScheduledTask 'VIDYORA online backup'`.
- Running the setup again changes the password for new copies only. Older copies keep the older password.
- **Weak point:** the copies are on one computer. If Neon and this computer fail together, everything is lost. Copy the newest `.locked` file to a USB stick now and then.

To get data back, open a copy with `.\scripts\open-online-backup.ps1`. It asks for the password and makes a `.dump` file, which `pg_restore` can put into an empty database. That file has no lock, so delete it afterwards. Ask for help before restoring into the live database, because it can overwrite newer work.

## Rehearsed on 28 December 2026

On the owner's computer, with 512 MB of memory, a tenth of a processor, an encrypted database and a main account without full powers: preparing the database, registering, logging in, opening pages, adding a PDF, refusing one that is too large, reading the news and refusing visitors who go around the website.

**Seen on the real services on 28 December 2026:** the website reaches the backend and the database, and the owner registered, confirmed the email and logged in. On 29 December 2026 the real AI answered a first question in the chat, with a chemistry equation.

**Not tried there yet:** whether chat answers appear piece by piece, uploads of up to 4 MB and chat photos, and whether emails also reach the inbox of other email services. The first one reached a Gmail inbox.
