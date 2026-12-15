# Examination Management module — Taha Yasin (24P-0561)

Proposal role: **Exams, questions and duration.**

## Files owned
| File | Purpose |
|---|---|
| `app/exams/routes.py` | Exam and question API |
| `app/exams/__init__.py` | Package marker |
| `app/templates/teacher.html` | Teacher dashboard: create exam, list exams, activate/deactivate, add MCQs, view results |

## Endpoints (`/api/exams`)
| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | / | teacher | create exam (`title`, `description`, `duration_minutes` 1-300) -> 201 |
| GET | / | logged in | list exams with `question_count`; students only see active ones |
| PATCH | /{id}/status | teacher | `is_active` true/false |
| POST | /{id}/questions | teacher | add MCQ (`question_text`, `option_a..d`, `correct_option` A-D, `marks`) |
| GET | /{id}/questions | logged in | questions; `correct_option` is sent **only to teachers**; students get 403 if exam inactive |

## Database tables
`exams(id, title, description, duration_minutes, is_active, created_by -> users.id)` and
`questions(id, exam_id -> exams.id, question_text, option_a..d, correct_option, marks)` (defined in `database/schema.sql`).

## Depends on other modules
* **Authentication (Momin):** `role_required("teacher")`, `login_required`, `session["user_id"]` -> `created_by`.
* **Results (Safwan):** `teacher.html` calls `GET /api/results/exam/{id}` to show the results panel.
* **Hizb:** `app/db.py` (`get_connection`), `static/js/api.js`, `base.html`, route `/teacher` in `pages.py`.

## Used by
Student module reads the same `exams` / `questions` tables; `student.html` and `exam.html` call `GET /api/exams` and `GET /api/exams/{id}/questions`.

## Test (after login as teacher@exam.com)
1. Open `http://127.0.0.1:8080/teacher`, create an exam (e.g. 10 minutes), add 2-3 questions, press Activate.
2. Log in as a student: the exam appears in the list; an exam with 0 questions cannot be started (409).
3. As a student call `/api/exams/1/questions`: no `correct_option` field in the answer.
