# RUET SyncSlot — Smart Room & Lab Allocation System

![CI](https://github.com/iftekharKaif/CSE3206-SWE-Lab6-RUETsyncslot/actions/workflows/ci.yml/badge.svg)

RUET SyncSlot digitises the weekly routine of the CSE department. Teachers free a
slot when a class is cancelled, and Class Representatives (CRs) or Teachers request
a room. A **First-Come, First-Served (FCFS)** engine gives every freed slot to the
oldest waiting request that fits.

* **Any Room request** – gets the chronologically next freed slot.
* **Specific Room request** (e.g. *CSE Lab 2*) – waits in that room's queue until that room is freed.
* A section can never be booked into a period where it already has a class.

CSE 3206 Software Engineering Sessional · Md. Iftekhar Hossain Kaif (Roll 2203149), individual project

---

## Functional modules

| # | Module | Main code |
|---|--------|-----------|
| 1 | Identity & Routine Baseline | `app/routes/auth.py`, `app/routes/dashboard.py`, `app/seed.py` |
| 2 | Smart FCFS Allocation Engine (dual queue) | `app/services/allocation.py` |
| 3 | Manual Cancellation | `app/services/cancellation.py`, `app/routes/cancel.py` |
| 4 | Conflict Validator | `app/services/conflict_validator.py` |
| 5 | Automated Notification System | `app/services/notification.py`, `app/routes/notifications.py` |

## Design patterns

| Pattern | Category | Where |
|---------|----------|-------|
| Builder | Creational | `BookingRequestBuilder` in `services/builder.py` |
| Template Method | Behavioral | `AllocationProcess.run()` in `services/allocation.py` |
| Observer | Behavioral | `CancellationService` (subject) → `AllocationEngine`, `ClassCancelledNotifier` |

## Tech stack

Python 3.11+, Flask 3, SQLite (built in), Jinja2 templates, pytest + unittest.mock,
pytest-cov, Selenium WebDriver, GitHub Actions.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python run.py                        # http://127.0.0.1:5000
```

The SQLite database (`instance/syncslot.db`) is created and filled with a demo routine
on first start. Reset it with `flask --app run reset-db`.

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| Teacher | `rahman`, `akter`, `hasan` | `teacher123` |
| CR | `cr_a`, `cr_b`, `cr_c` (sections CSE-22-A/B/C) | `cr123` |

Working days and period times are in `app/config.py`.

## Tests

```bash
pytest -m "not e2e" --cov=app --cov-report=term-missing   # unit + integration
pytest -m e2e                                             # Selenium (needs Chrome)
```

* `tests/unit` – TDD unit tests; the database, e-mail gateway and clock are **mocked**.
* `tests/integration` – repository on real SQLite and HTTP tests via the Flask test client.
* `tests/e2e` – Selenium drives headless Chrome against a live server.

## Continuous Integration

`.github/workflows/ci.yml` runs on every push and pull request:
1. unit + integration tests on Python 3.11 and 3.12 with a 90 % coverage gate,
2. coverage table in the job summary and HTML report as an artifact,
3. the Selenium end-to-end test in headless Chrome.

`main` and `develop` are protected: a PR can only be merged when CI is green. As a solo developer I self-review every PR against a checklist.

## Git workflow

* Branches: `main` (release) ← `develop` (integration) ← `feat/<module>`, `fix/<bug>`, `test/<scope>`, `ci/<scope>`, `docs/<scope>`
* Commits follow Conventional Commits: `feat(engine): add specific-room queue`, `test(validator): add basis-path cases`, `fix(cancel): block past dates`
* Every feature is merged through a pull request with a self-review.

## Project structure

```
app/
  __init__.py            app factory, blueprint registration, reset-db command
  config.py              settings, working days, periods
  schema.sql  db.py      SQLite schema and connection
  repository.py          all SQL in one place
  models.py  seed.py     data classes and demo data
  services/              builder, allocation (engine), cancellation, conflict validator, notification
  routes/                auth, dashboard/routine, cancel, requests/queue, notifications
  templates/  static/    Jinja2 pages and CSS
tests/  unit/  integration/  e2e/
.github/workflows/ci.yml
docs/report_latex/       LaTeX project report
```

## AI usage statement

Claude (Anthropic) was used to scaffold boilerplate (templates, CSS, CI YAML), to suggest
edge-case tests and to review code. All generated code was read, tested and can be
explained by me. See Section 8.6 "My Work and AI Assistance" in the report.
