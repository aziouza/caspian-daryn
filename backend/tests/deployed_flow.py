"""Functional checks on the disposable Compose CI service only."""
import os
import subprocess
import time

import httpx

from app.mfa import cipher, code_at, encrypt_seed, new_seed
from app.security import password_hash


if os.environ.get("CASPIAN_CI_DISPOSABLE") != "1" or os.environ.get("APP_ORIGIN") != "https://synthetic.example":
    raise SystemExit("Only the disposable CI Compose stack is supported")

def owner_sql(statement):
    subprocess.run(
        ["docker", "compose", "exec", "-T", "db", "psql", "-v", "ON_ERROR_STOP=1",
         "-U", "caspian_owner", "-d", "caspian"], input=statement,
        text=True, check=True, capture_output=True,
    )


def check_runtime():
    return subprocess.run(
        ["docker", "compose", "exec", "-T", "api", "python", "-c",
         "import os; from app.db import Database; from app.migrate import verify_runtime; "
         "verify_runtime(Database(os.environ['DATABASE_URL']))"],
        text=True, capture_output=True,
    )


assert check_runtime().returncode == 0
for table, privilege in (("staff", "INSERT"), ("audit_log", "UPDATE"),
                         ("certificates", "DELETE"), ("certificates", "TRUNCATE")):
    owner_sql(f"GRANT {privilege} ON public.{table} TO caspian_app;")
    try:
        rejected = check_runtime()
        assert rejected.returncode != 0
        assert "table grants differ" in rejected.stderr
    finally:
        owner_sql(f"REVOKE {privilege} ON public.{table} FROM caspian_app;")
    assert check_runtime().returncode == 0
print("PASS: production startup grant contract rejects unauthorized added privileges")

origin = os.environ["APP_ORIGIN"]
password = "synthetic-compose-only-long-password!"
seed = new_seed()
hash_value = password_hash(password)
encrypted = encrypt_seed(cipher(os.environ["MFA_ENCRYPTION_KEY"]), seed)
assert "'" not in encrypted and "'" not in hash_value
subprocess.run(
    ["docker", "compose", "exec", "-T", "db", "psql", "-v", "ON_ERROR_STOP=1",
     "-U", "caspian_owner", "-d", "caspian"],
    input=f"""INSERT INTO staff VALUES ('compose-test-staff','compose-test-admin','{hash_value}','admin',1);
               INSERT INTO staff_mfa VALUES ('compose-test-staff','{encrypted}',-1);
               INSERT INTO staff VALUES ('compose-no-mfa','compose-no-mfa','{hash_value}','operator',1);""",
    text=True, check=True, capture_output=True,
)

with httpx.Client(base_url="http://127.0.0.1:8000", timeout=10, trust_env=False) as c:
    headers = {"Origin": origin}
    forbidden = c.get("/api/certificates/page")
    assert forbidden.status_code == 401
    rejected = c.post("/api/login", headers=headers, json={"username":"compose-no-mfa","password":password})
    assert rejected.status_code == 401
    login = c.post("/api/login", headers=headers, json={
        "username":"compose-test-admin", "password":password,
        "otp":code_at(seed, int(time.time())//30),
    })
    assert login.is_success, login.status_code
    cookie = login.headers["set-cookie"].lower()
    assert all(attr in cookie for attr in ("secure", "httponly", "samesite=strict"))
    # Host loopback isolates this HTTP smoke test; public production must terminate HTTPS.
    headers["Cookie"] = "__Host-cd_session=" + login.cookies["__Host-cd_session"]
    headers["X-CSRF-Token"] = login.json()["csrf"]
    issue = c.post("/api/certificates", headers=headers, json={
        "number":"CI-COMPOSE-1", "kind":"certificate", "recipient":"Synthetic Example",
        "issuer":"CI", "purpose":"Readiness", "issued_on":"2026-12-21",
    })
    assert issue.status_code == 201, issue.status_code
    code = issue.json()["code"]
    from pypdf import PdfReader
    import io
    png = c.get(f"/api/certificates/{code}/qr", headers=headers)
    pdf = c.get(f"/api/certificates/{code}/pdf", headers=headers)
    assert png.is_success and png.content.startswith(b"\x89PNG")
    assert pdf.is_success and "Synthetic Example" in PdfReader(io.BytesIO(pdf.content)).pages[0].extract_text()
    listed = c.get("/api/certificates/page", headers=headers)
    assert listed.json()["items"][0]["code"] == code
    found = c.post("/api/certificates/search", headers=headers, json={"q":"CI-COMPOSE-1","status":"valid"})
    assert found.is_success and [row["code"] for row in found.json()["items"]] == [code]
    lookup = c.post("/api/verify", headers={"Origin":origin}, json={"code":code})
    assert lookup.json()["recipient"] == "S*** E***"
    assert c.get("/api/audit", headers=headers).is_success
    assert c.post(f"/api/certificates/{code}/revoke", headers=headers).is_success
    assert c.post("/api/verify", headers={"Origin":origin}, json={"code":code}).json() == {"status":"revoked"}
    assert c.post("/api/logout", headers=headers).is_success
print("PASS: restricted runtime account, MFA login, secure cookie, issue, page, public verification, audit, revoke, logout")
