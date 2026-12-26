# 1. The backend runs inside Docker during development

Date: 26 December 2026. Status: accepted.

## Problem

Windows Smart App Control is on. It blocks programs without a trusted signature. That includes the Python 3.14 that uv downloads, and compiled parts of `psycopg` (the PostgreSQL connection) and `mypy` (the type checker), even with a signed Python.

## Decision

Run the backend and its tests in a Linux container. Smart App Control stays on. The website runs directly on Windows, where nothing it needs is blocked.

## Results

- Development matches production more closely, and Python is not needed on Windows.
- Backend commands start with `docker compose exec api`. The scripts do this for you.
- Backend code changes are found by checking files repeatedly, which uses a little more processor time.
