from flask import Blueprint, request, jsonify, session, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from app.db import get_connection
from app.auth.utils import login_required, role_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def served_by():
    return current_app.config["SERVER_LABEL"]


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not full_name or not email or not password:
        return jsonify({"error": "full_name, email and password are required"}), 400
    if "@" not in email:
        return jsonify({"error": "Invalid email address"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cur.fetchone():
            return jsonify({"error": "Email already registered"}), 409
        cur.execute(
            "INSERT INTO users (full_name, email, password_hash, role) "
            "VALUES (%s, %s, %s, 'student')",
            (full_name, email, generate_password_hash(password)))
        conn.commit()
        return jsonify({"message": "Registered successfully",
                        "user_id": cur.lastrowid,
                        "served_by": served_by()}), 201
    finally:
        cur.close()
        conn.close()


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT id, full_name, email, password_hash, role "
                    "FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
    finally:
        cur.close()
        conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    session.clear()
    session["user_id"] = user["id"]
    session["role"] = user["role"]
    session["full_name"] = user["full_name"]
    return jsonify({"message": "Login successful",
                    "user": {"id": user["id"], "full_name": user["full_name"],
                             "email": user["email"], "role": user["role"]},
                    "served_by": served_by()})


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out", "served_by": served_by()})


@auth_bp.route("/me")
@login_required
def me():
    return jsonify({"user": {"id": session["user_id"],
                             "full_name": session["full_name"],
                             "role": session["role"]},
                    "served_by": served_by()})


@auth_bp.route("/users")
@role_required("teacher")
def list_users():
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT id, full_name, email, role FROM users ORDER BY id")
        users = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return jsonify({"users": users, "served_by": served_by()})
from flask import Blueprint, request, jsonify, session, current_app
from app.db import get_connection
from app.auth.utils import login_required, role_required

exams_bp = Blueprint("exams", __name__, url_prefix="/api/exams")


def served_by():
    return current_app.config["SERVER_LABEL"]


@exams_bp.route("/", methods=["POST"], strict_slashes=False)
@role_required("teacher")
def create_exam():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    duration = data.get("duration_minutes")

    if not title:
        return jsonify({"error": "title is required"}), 400
    if not isinstance(duration, int) or duration < 1 or duration > 300:
        return jsonify({"error": "duration_minutes must be a whole number from 1 to 300"}), 400

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO exams (title, description, duration_minutes, created_by) "
            "VALUES (%s, %s, %s, %s)",
            (title, description, duration, session["user_id"]))
        conn.commit()
        return jsonify({"message": "Exam created", "exam_id": cur.lastrowid,
                        "served_by": served_by()}), 201
    finally:
        cur.close()
        conn.close()


@exams_bp.route("/", methods=["GET"], strict_slashes=False)
@login_required
def list_exams():
    sql = ("SELECT e.id, e.title, e.description, e.duration_minutes, e.is_active, "
           "(SELECT COUNT(*) FROM questions q WHERE q.exam_id = e.id) AS question_count "
           "FROM exams e ")
    if session.get("role") != "teacher":
        sql += "WHERE e.is_active = 1 "
    sql += "ORDER BY e.id DESC"

    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql)
        exams = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return jsonify({"exams": exams, "served_by": served_by()})


@exams_bp.route("/<int:exam_id>/status", methods=["PATCH"])
@role_required("teacher")
def set_status(exam_id):
    data = request.get_json(silent=True) or {}
    if "is_active" not in data:
        return jsonify({"error": "is_active (true or false) is required"}), 400

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id FROM exams WHERE id = %s", (exam_id,))
        if not cur.fetchone():
            return jsonify({"error": "Exam not found"}), 404
        cur.execute("UPDATE exams SET is_active = %s WHERE id = %s",
                    (1 if data["is_active"] else 0, exam_id))
        conn.commit()
        return jsonify({"message": "Exam status updated", "served_by": served_by()})
    finally:
        cur.close()
        conn.close()


@exams_bp.route("/<int:exam_id>/questions", methods=["POST"])
@role_required("teacher")
def add_question(exam_id):
    data = request.get_json(silent=True) or {}
    text = (data.get("question_text") or "").strip()
    options = [(data.get("option_" + k) or "").strip() for k in "abcd"]
    correct = (data.get("correct_option") or "").upper()
    marks = data.get("marks", 1)

    if not text or not all(options):
        return jsonify({"error": "question_text and option_a to option_d are required"}), 400
    if correct not in ("A", "B", "C", "D"):
        return jsonify({"error": "correct_option must be A, B, C or D"}), 400
    if not isinstance(marks, int) or marks < 1:
        return jsonify({"error": "marks must be a whole number of 1 or more"}), 400

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id FROM exams WHERE id = %s", (exam_id,))
        if not cur.fetchone():
            return jsonify({"error": "Exam not found"}), 404
        cur.execute(
            "INSERT INTO questions (exam_id, question_text, option_a, option_b, "
            "option_c, option_d, correct_option, marks) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (exam_id, text, options[0], options[1], options[2], options[3], correct, marks))
        conn.commit()
        return jsonify({"message": "Question added", "question_id": cur.lastrowid,
                        "served_by": served_by()}), 201
    finally:
        cur.close()
        conn.close()


@exams_bp.route("/<int:exam_id>/questions", methods=["GET"])
@login_required
def get_questions(exam_id):
    is_teacher = session.get("role") == "teacher"

    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT id, title, duration_minutes, is_active FROM exams WHERE id = %s",
                    (exam_id,))
        exam = cur.fetchone()
        if not exam:
            return jsonify({"error": "Exam not found"}), 404
        if not is_teacher and not exam["is_active"]:
            return jsonify({"error": "This exam is not available"}), 403

        columns = "id, question_text, option_a, option_b, option_c, option_d, marks"
        if is_teacher:
            columns += ", correct_option"
        cur.execute("SELECT " + columns + " FROM questions WHERE exam_id = %s ORDER BY id",
                    (exam_id,))
        questions = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return jsonify({"exam": exam, "questions": questions, "served_by": served_by()})
