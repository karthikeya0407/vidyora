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

## Not verified

- Tests in a real browser are not automated yet. Playwright arrives with login in Phase 1.
- Only one browser engine and two screen sizes were looked at.
- Telugu and Hindi sentences on the home page need a check by a fluent speaker.

## Pending

Phases 1 to 9: see [BLUEPRINT.md](BLUEPRINT.md), section 7.

## Needed from the owner

- Original logo file (SVG or large PNG).
- Legal advice on children's data before anyone under 18 uses VIDYORA.
