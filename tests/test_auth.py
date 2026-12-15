"""
Automatic test for the Authentication module (Momin Tahoor).

It talks to a RUNNING server over HTTP, exactly like a browser would.

Usage examples
  python tests/test_auth.py http://127.0.0.1:5001                  (one server)
  python tests/test_auth.py http://127.0.0.1:8080                  (through Nginx)
  python tests/test_auth.py http://127.0.0.1:5001 http://127.0.0.1:5002
        ^ second URL = a DIFFERENT server: checks that a login made on the first
          server is also accepted by the second one (shared SECRET_KEY).

Optional: the teacher tests use teacher@exam.com / Teacher@123 (the account made by
scripts/create_teacher.py). If that account does not exist those tests are skipped.
"""
import sys
import time
import requests

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:5001"
OTHER = sys.argv[2].rstrip("/") if len(sys.argv) > 2 else None
TEACHER = ("teacher@exam.com", "Teacher@123")

passed = failed = skipped = 0


def check(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print("  PASS  " + name)
    else:
        failed += 1
        print("  FAIL  " + name + ("   -> " + str(detail) if detail else ""))


def skip(name, why):
    global skipped
    skipped += 1
    print("  SKIP  " + name + "   (" + why + ")")


def post(s, path, body=None, base=BASE):
    return s.post(base + path, json=body, timeout=10)


def get(s, path, base=BASE):
    return s.get(base + path, timeout=10)


email = "test_" + str(int(time.time())) + "@example.com"
password = "Secret@123"

print("Testing authentication against " + BASE)

print("\n[1] Registration")
s = requests.Session()
r = post(s, "/api/auth/register", {"full_name": "Test Student", "email": email, "password": password})
check("register new student -> 201", r.status_code == 201, r.text)
check("response says which server answered (served_by)", "served_by" in r.json())
r = post(s, "/api/auth/register", {"full_name": "Test Student", "email": email, "password": password})
check("same e-mail again -> 409", r.status_code == 409, r.status_code)
r = post(s, "/api/auth/register", {"full_name": "", "email": "a@b.com", "password": "123456"})
check("empty name -> 400", r.status_code == 400, r.status_code)
r = post(s, "/api/auth/register", {"full_name": "X", "email": "not-an-email", "password": "123456"})
check("e-mail without @ -> 400", r.status_code == 400, r.status_code)
r = post(s, "/api/auth/register", {"full_name": "X", "email": "short@example.com", "password": "123"})
check("password shorter than 6 -> 400", r.status_code == 400, r.status_code)
r = s.post(BASE + "/api/auth/register", data="this is not json", timeout=10)
check("garbage body does not crash (400)", r.status_code == 400, r.status_code)

print("\n[2] Login")
s = requests.Session()
r = post(s, "/api/auth/login", {"email": email, "password": "wrong-password"})
check("wrong password -> 401", r.status_code == 401, r.status_code)
r = post(s, "/api/auth/login", {"email": "nobody@example.com", "password": password})
check("unknown e-mail -> 401 (same message, so attackers learn nothing)",
      r.status_code == 401 and r.json().get("error") == "Invalid email or password", r.text)
r = post(s, "/api/auth/login", {"email": email.upper(), "password": password})
check("login ignores e-mail upper/lower case -> 200", r.status_code == 200, r.status_code)
user = r.json().get("user", {})
check("new accounts always get role 'student'", user.get("role") == "student", user)
check("password / hash is never sent back", "password" not in r.text and "password_hash" not in r.text)
check("session cookie is set", any("session" in c.name for c in s.cookies), s.cookies)

print("\n[3] Session and access control")
r = get(s, "/api/auth/me")
check("/me while logged in -> 200", r.status_code == 200, r.status_code)
check("/me returns the right name", r.json().get("user", {}).get("full_name") == "Test Student", r.text)
r = get(requests.Session(), "/api/auth/me")
check("/me without login -> 401", r.status_code == 401, r.status_code)
r = get(s, "/api/auth/users")
check("student opening teacher-only /users -> 403", r.status_code == 403, r.status_code)
r = get(requests.Session(), "/api/auth/users")
check("anonymous opening /users -> 401", r.status_code == 401, r.status_code)
tampered = requests.Session()
tampered.cookies.set("session", "this.is.not.a.valid.cookie")
check("forged session cookie is rejected -> 401", get(tampered, "/api/auth/me").status_code == 401)

print("\n[4] Teacher role")
t = requests.Session()
r = post(t, "/api/auth/login", {"email": TEACHER[0], "password": TEACHER[1]})
if r.status_code == 200:
    check("teacher login -> role teacher", r.json()["user"]["role"] == "teacher", r.text)
    r = get(t, "/api/auth/users")
    check("teacher can list users -> 200", r.status_code == 200, r.status_code)
    users = r.json().get("users", [])
    check("user list contains the student we registered", any(u["email"] == email for u in users))
    check("user list never contains password hashes", "password_hash" not in r.text)
else:
    skip("teacher tests", "teacher account not found - run scripts/create_teacher.py")

print("\n[5] Logout")
r = post(s, "/api/auth/logout")
check("logout -> 200", r.status_code == 200, r.status_code)
check("/me after logout -> 401", get(s, "/api/auth/me").status_code == 401)

print("\n[6] Several requests in a row (when BASE is Nginx these hit different servers)")
s = requests.Session()
post(s, "/api/auth/login", {"email": email, "password": password})
servers, ok = set(), 0
for _ in range(9):
    r = get(s, "/api/auth/me")
    if r.status_code == 200:
        ok += 1
        servers.add(r.json().get("served_by"))
check("9 of 9 requests stayed logged in", ok == 9, ok)
print("        servers that answered: " + ", ".join(sorted(str(x) for x in servers)))

if OTHER:
    print("\n[7] Same login used on a DIFFERENT server (" + OTHER + ")")
    s = requests.Session()
    post(s, "/api/auth/login", {"email": email, "password": password})
    r1 = get(s, "/api/auth/me", BASE)
    r2 = get(s, "/api/auth/me", OTHER)
    check("first server accepts the cookie", r1.status_code == 200, r1.status_code)
    check("second server accepts the SAME cookie", r2.status_code == 200, r2.status_code)
    if r1.ok and r2.ok:
        check("they really are different servers",
              r1.json()["served_by"] != r2.json()["served_by"], (r1.json()["served_by"], r2.json()["served_by"]))
else:
    print("\n[7] Cross-server test skipped (give a second URL to run it)")

print("\nRESULT: %d passed, %d failed, %d skipped" % (passed, failed, skipped))
sys.exit(1 if failed else 0)
