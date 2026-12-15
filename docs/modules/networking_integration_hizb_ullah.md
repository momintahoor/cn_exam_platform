# Networking and Integration — Hizb Ullah (24P-0623)

Proposal role: **Nginx, load balancing, monitoring and integration.** This zip also contains the project skeleton
(app factory, config, database connection, shared front-end files, schema, scripts, docs, tests).

## What is in this part
| Area | Files |
|---|---|
| App skeleton | `run.py`, `app/__init__.py` (registers all blueprints), `app/config.py`, `app/db.py`, `app/pages.py` (HTML routes) |
| Health check | `app/health/routes.py` -> `GET /health` (200 UP / 503 DOWN, checks MySQL) |
| Load balancing | `nginx/exam.conf` (round-robin on port 8080, adds `X-Upstream-Server` header) |
| Monitoring / failover | `monitor/monitor.py` (checks 5001-5003 every 3 s, rewrites `nginx/upstream.conf`, reloads Nginx, updates `server_status`) |
| Run scripts | `scripts/start_all.ps1`, `start_servers.ps1`, `stop_servers.ps1`, `start_monitor.ps1`, `stop_monitor.ps1`, `restart_nginx.ps1` |
| Shared front-end | `app/templates/base.html`, `app/static/js/api.js`, `app/static/css/style.css` |
| Database | `database/schema.sql` (all tables), `database/seed.sql` |
| Testing | `tests/load_test.py` |
| Documentation / evidence | `README.md`, `docs/*` (API, diagrams, test results, demo script, Wireshark captures, load-test logs) |
| Config | `.gitignore` (hides `.env`, `venv/`, logs, generated `nginx/upstream.conf`), `.env.example`, `requirements.txt` |

## Integration rules
* All Flask servers must read the **same `.env`** (same `SECRET_KEY`) — otherwise logins do not work across servers.
* `app/__init__.py` imports the blueprints of every module: `auth`, `exams`, `student`, `results`, `health`.
  **The application starts only when all five members' files are in the folder.**
* `student/routes.py` imports `app.results.service`.
* Paths in `nginx/exam.conf`, `monitor/monitor.py` and `scripts/restart_nginx.ps1` assume `D:\cn_lab_project` and `D:\nginx-1.28.0`;
  edit them if your folders are different.

## Run
See `README.md` (setup) and `docs/DEMO_SCRIPT.md`. Copy `.env.example` to `.env` and fill in the real values (never commit `.env`).
