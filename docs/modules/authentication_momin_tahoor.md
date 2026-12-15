# Authentication module — Momin Tahoor (24P-0568)

Proposal role: **Registration, login, password security and user roles.**

## Files owned
| File | Purpose |
|---|---|
| `app/auth/routes.py` | Endpoints: register, login, logout, me, users |
| `app/auth/utils.py` | `login_required` and `role_required(role)` guards used by every other module |
| `app/auth/__init__.py` | Makes `auth` a package |
| `app/templates/login.html`, `register.html` | Login and student registration pages |
| `app/templates/placeholder.html` | Early test dashboard (not used by `pages.py` now) |
| `scripts/create_teacher.py` | Creates `teacher@exam.com` / `Teacher@123` |
| `tests/test_auth.py` | Automatic HTTP test (added) |
| `docs/modules/postman_auth_collection.json` | Postman requests (added) |
| `docs/modules/auth_routes_improved_OPTIONAL.py` | Optional safer `routes.py` (see below) |

## Endpoints (`/api/auth`)
| Method | Path | Access | Result |
|---|---|---|---|
| POST | /register | public | creates a **student** (full_name, email, password >= 6) -> 201 / 400 / 409 |
| POST | /login | public | checks password hash, stores `user_id`, `role`, `full_name` in the session cookie -> 200 / 401 |
| POST | /logout | any | clears session |
| GET | /me | logged in | current user (pages use it to guard themselves) |
| GET | /users | teacher | all users (never returns password hashes) |

## How it works
1. Password is stored only as a salted scrypt hash (`generate_password_hash`).
2. Login compares hashes (`check_password_hash`) and writes the user into Flask's **signed session cookie**.
3. The cookie is sent with every request. All 3 servers share the same `SECRET_KEY`, so any server accepts it —
   this is why Nginx needs no sticky sessions and users stay logged in when one server crashes.
4. `401` = not logged in, `403` = logged in with the wrong role.

## Contract with other modules (do not change without telling the team)
`session["user_id"]`, `session["role"]`, `session["full_name"]`; roles exactly `student` / `teacher`;
`login_required`, `role_required(role)`; the `served_by` key in JSON; table `users`.

## Used by
Exams (teacher-only routes, `created_by`), Student answers (`role_required("student")`, `session["user_id"]`),
Results (ownership check), every page (`/api/auth/me`, `/api/auth/logout`).

## Test
```powershell
python tests\test_auth.py http://127.0.0.1:8080
python tests\test_auth.py http://127.0.0.1:5001 http://127.0.0.1:5002   # same login accepted by two servers
```
Expected: `0 failed`. (Teacher checks are skipped if `scripts\create_teacher.py` was not run.)

## Optional improved version
`auth_routes_improved_OPTIONAL.py` keeps all URLs/JSON identical and adds: length checks, clean 409 when two servers register
the same e-mail at the same instant, JSON 503 when MySQL is unreachable. To use: copy it over `app/auth/routes.py` after
the team agrees.

## Known limits (prototype)
HTTP only (passwords visible in Wireshark), no brute-force limit, teachers can list but not delete/reset accounts,
role is cached in the cookie until next login.
