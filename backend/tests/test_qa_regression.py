import io
import zipfile
import pytest
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.student import Student
from app.auth.security import hash_password


def _make_pdf(text: str = "Python FastAPI React SQLAlchemy Developer") -> bytes:
    return (
        b"%PDF-1.4\n1 0 obj<<>>endobj\n2 0 obj<<>>endobj\n"
        b"3 0 obj<</Length 60>>stream\nBT /F1 12 Tf 72 720 Td ("
        + text.encode()
        + b") Tj ET\nendstream\nendobj\n"
        b"trailer<<>>\n%%EOF"
    )


def _make_docx() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"></Types>',
        )
        z.writestr(
            "word/document.xml",
            "<w:document><body><w:p><w:r><w:t>Resume Python React SQL</w:t></w:r></w:p></body></w:document>",
        )
    return buf.getvalue()


def _seed_multi_tenant_world(db_session):
    sa = User(email="qa_sa@talentmatrix.com", password_hash=hash_password("Password@123!"), role="super_admin")
    inst_a = Institute(name="QA Institute Alpha", domain="alpha.edu", code="QA-ALPHA")
    inst_b = Institute(name="QA Institute Beta", domain="beta.edu", code="QA-BETA")
    db_session.add_all([sa, inst_a, inst_b])
    db_session.flush()

    ia_u = User(email="ia_alpha@alpha.edu", password_hash=hash_password("Password@123!"), role="institute_admin")
    ib_u = User(email="ia_beta@beta.edu", password_hash=hash_password("Password@123!"), role="institute_admin")
    st_a_u = User(email="st_alpha@alpha.edu", password_hash=hash_password("Password@123!"), role="student")
    st_b_u = User(email="st_beta@beta.edu", password_hash=hash_password("Password@123!"), role="student")
    db_session.add_all([ia_u, ib_u, st_a_u, st_b_u])
    db_session.flush()

    db_session.add_all([
        InstituteAdmin(user_id=ia_u.id, institute_id=inst_a.id, full_name="Alpha Admin"),
        InstituteAdmin(user_id=ib_u.id, institute_id=inst_b.id, full_name="Beta Admin"),
    ])
    st_a = Student(
        user_id=st_a_u.id, institute_id=inst_a.id, enrollment_number="QA-A-101",
        full_name="Alpha Student", current_cgpa=8.8, profile_status="approved", is_active=True
    )
    st_b = Student(
        user_id=st_b_u.id, institute_id=inst_b.id, enrollment_number="QA-B-202",
        full_name="Beta Student", current_cgpa=9.1, profile_status="pending", is_active=True
    )
    db_session.add_all([st_a, st_b])
    db_session.commit()
    return {
        "sa": sa, "inst_a": inst_a, "inst_b": inst_b,
        "ia_u": ia_u, "ib_u": ib_u, "st_a": st_a, "st_b": st_b,
    }


def _login(test_client, identifier: str, password: str, is_enrollment: bool = False) -> dict:
    payload = {"password": password}
    if is_enrollment:
        payload["enrollment_number"] = identifier
    else:
        payload["email"] = identifier
    res = test_client.post("/api/v1/auth/login", json=payload)
    assert res.status_code == 200, res.text
    return res.json()


def test_qa_auth_lockout_and_invalid_inputs(test_client, db_session):
    _seed_multi_tenant_world(db_session)
    # Empty credentials
    r_empty = test_client.post("/api/v1/auth/login", json={"email": "", "password": ""})
    assert r_empty.status_code == 400

    # Invalid password 5 times -> lockout on 6th
    for _ in range(5):
        r_bad = test_client.post("/api/v1/auth/login", json={"email": "st_alpha@alpha.edu", "password": "wrong"})
        assert r_bad.status_code == 400

    r_locked = test_client.post("/api/v1/auth/login", json={"email": "st_alpha@alpha.edu", "password": "Password@123!"})
    assert r_locked.status_code == 403


def test_qa_rbac_and_sqli_safety(test_client, db_session):
    _seed_multi_tenant_world(db_session)
    st_tok = _login(test_client, "QA-A-101", "Password@123!", is_enrollment=True)["access_token"]
    ia_tok = _login(test_client, "ia_alpha@alpha.edu", "Password@123!")["access_token"]

    # Unauthenticated blocked
    assert test_client.get("/api/v1/students/profile").status_code == 401
    # Student / Institute blocked from Super Admin
    assert test_client.get("/api/v1/admin/institutes", headers={"Authorization": f"Bearer {st_tok}"}).status_code == 403
    assert test_client.get("/api/v1/admin/institutes", headers={"Authorization": f"Bearer {ia_tok}"}).status_code == 403

    # SQL injection payload in global search handled safely via parameterized SQLAlchemy queries
    r_sqli = test_client.get("/api/v1/search/global", params={"q": "' OR 1=1--"}, headers={"Authorization": f"Bearer {st_tok}"})
    assert r_sqli.status_code == 200


def test_qa_file_upload_boundaries(test_client, db_session, monkeypatch):
    _seed_multi_tenant_world(db_session)
    monkeypatch.setattr("app.services.ai_service._ai_router_instance", None, raising=False)
    st_tok = _login(test_client, "QA-A-101", "Password@123!", is_enrollment=True)["access_token"]
    hdr = {"Authorization": f"Bearer {st_tok}"}

    # Valid DOCX
    r_docx = test_client.post(
        "/api/v1/resume/upload",
        files={"file": ("cv.docx", _make_docx(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=hdr,
    )
    assert r_docx.status_code == 200

    # Reject executable
    r_exe = test_client.post(
        "/api/v1/resume/upload",
        files={"file": ("bad.exe", b"MZ\x90\x00", "application/octet-stream")},
        headers=hdr,
    )
    assert r_exe.status_code == 400

    # Reject oversized (>10MB)
    r_big = test_client.post(
        "/api/v1/resume/upload",
        files={"file": ("big.pdf", b"%PDF-1.4\n" + b"A" * (11 * 1024 * 1024), "application/pdf")},
        headers=hdr,
    )
    assert r_big.status_code == 400


def test_qa_assessment_grading_and_duplicate_block(test_client, db_session):
    _seed_multi_tenant_world(db_session)
    ia_tok = _login(test_client, "ia_alpha@alpha.edu", "Password@123!")["access_token"]
    st_tok = _login(test_client, "QA-A-101", "Password@123!", is_enrollment=True)["access_token"]

    r_create = test_client.post(
        "/api/v1/assessments/create",
        headers={"Authorization": f"Bearer {ia_tok}"},
        json={
            "title": "QA Grading Exam",
            "description": "Regression",
            "time_limit": 20,
            "is_published": True,
            "questions": [
                {
                    "question_text": "2+2?",
                    "points": 10,
                    "options": [
                        {"option_text": "4", "is_correct": True},
                        {"option_text": "5", "is_correct": False},
                    ],
                }
            ],
        },
    )
    assert r_create.status_code in (200, 201)
    aid = r_create.json()["id"]
    det = test_client.get(f"/api/v1/assessments/detail/{aid}", headers={"Authorization": f"Bearer {st_tok}"}).json()
    q = det["questions"][0]

    sub_payload = {
        "answers": [{"question_id": q["id"], "selected_option_id": q["options"][0]["id"]}],
        "time_taken_seconds": 15,
        "marks_obtained": 9999,
    }
    r_sub1 = test_client.post(f"/api/v1/assessments/submit/{aid}", headers={"Authorization": f"Bearer {st_tok}"}, json=sub_payload)
    assert r_sub1.status_code == 200
    assert r_sub1.json()["marks_obtained"] == 10.0

    r_sub2 = test_client.post(f"/api/v1/assessments/submit/{aid}", headers={"Authorization": f"Bearer {st_tok}"}, json=sub_payload)
    assert r_sub2.status_code == 400


def test_qa_multi_tenant_recruiter_and_student_isolation_pass(test_client, db_session):
    world = _seed_multi_tenant_world(db_session)
    sa_tok = _login(test_client, "qa_sa@talentmatrix.com", "Password@123!")["access_token"]
    ia_tok = _login(test_client, "ia_alpha@alpha.edu", "Password@123!")["access_token"]

    # Inst A cannot edit Inst B's student via /institutes/students/{id}
    r_upd = test_client.put(
        f"/api/v1/institutes/students/{world['st_b'].id}",
        headers={"Authorization": f"Bearer {ia_tok}"},
        json={"full_name": "Cross Tenant Hack"},
    )
    assert r_upd.status_code == 403

    # Register two companies
    c1 = test_client.post("/api/v1/admin/company-codes/generate", headers={"Authorization": f"Bearer {sa_tok}"}, json={"target_company_name": "CoOne"}).json()
    c2 = test_client.post("/api/v1/admin/company-codes/generate", headers={"Authorization": f"Bearer {sa_tok}"}, json={"target_company_name": "CoTwo"}).json()

    test_client.post("/api/v1/auth/register/recruiter", json={
        "full_name": "R1", "email": "r1@coone.com", "password": "Password@123!",
        "company_name": "CoOne", "company_registration_code": c1["code"], "designation": "HR"
    })
    test_client.post("/api/v1/auth/register/recruiter", json={
        "full_name": "R2", "email": "r2@cotwo.com", "password": "Password@123!",
        "company_name": "CoTwo", "company_registration_code": c2["code"], "designation": "HR"
    })
    test_client.post(f"/api/v1/admin/company-codes/{c1['id']}/approve", headers={"Authorization": f"Bearer {sa_tok}"})
    test_client.post(f"/api/v1/admin/company-codes/{c2['id']}/approve", headers={"Authorization": f"Bearer {sa_tok}"})

    r1_tok = _login(test_client, "r1@coone.com", "Password@123!")["access_token"]
    r2_tok = _login(test_client, "r2@cotwo.com", "Password@123!")["access_token"]

    job = test_client.post("/api/v1/companies/jobs", headers={"Authorization": f"Bearer {r1_tok}"}, json={"title": "CoOne Dev", "min_cgpa": 7.0}).json()
    jid = job["job_id"]
    assert test_client.get(f"/api/v1/companies/jobs/{jid}/applicants", headers={"Authorization": f"Bearer {r2_tok}"}).status_code in (403, 404)
    assert test_client.delete(f"/api/v1/companies/jobs/{jid}", headers={"Authorization": f"Bearer {r2_tok}"}).status_code in (403, 404)


# Tracked unfixed QA bugs codified as xfail regression tests (remove xfail once fixed)
@pytest.mark.xfail(reason="BUG-001: /workflows/download-file allows unauthenticated LFI / path traversal", strict=False)
def test_qa_bug_001_download_file_lfi_and_auth(test_client):
    r = test_client.get("/api/v1/workflows/download-file", params={"path": "app/core/config.py"})
    assert r.status_code in (401, 403, 400)


@pytest.mark.xfail(reason="BUG-002: /assessments/detail/{id} exposes Option.is_correct to students", strict=False)
def test_qa_bug_002_assessment_answer_leak(test_client, db_session):
    _seed_multi_tenant_world(db_session)
    ia_tok = _login(test_client, "ia_alpha@alpha.edu", "Password@123!")["access_token"]
    st_tok = _login(test_client, "QA-A-101", "Password@123!", is_enrollment=True)["access_token"]
    aid = test_client.post(
        "/api/v1/assessments/create",
        headers={"Authorization": f"Bearer {ia_tok}"},
        json={"title": "Leak Check", "questions": [{"question_text": "Q?", "points": 5, "options": [{"option_text": "A", "is_correct": True}]}]},
    ).json()["id"]
    det = test_client.get(f"/api/v1/assessments/detail/{aid}", headers={"Authorization": f"Bearer {st_tok}"})
    assert "is_correct" not in det.text


@pytest.mark.xfail(reason="BUG-003/004: Cross-tenant workflow student approval & assessment deletion", strict=False)
def test_qa_bug_003_cross_tenant_workflows(test_client, db_session):
    world = _seed_multi_tenant_world(db_session)
    ia_tok = _login(test_client, "ia_alpha@alpha.edu", "Password@123!")["access_token"]
    ib_tok = _login(test_client, "ia_beta@beta.edu", "Password@123!")["access_token"]
    assert test_client.post(f"/api/v1/workflows/students/{world['st_b'].id}/approve", headers={"Authorization": f"Bearer {ia_tok}"}).status_code == 403
    aid = test_client.post(
        "/api/v1/assessments/create",
        headers={"Authorization": f"Bearer {ia_tok}"},
        json={"title": "Alpha Exam", "questions": [{"question_text": "Q?", "points": 5, "options": [{"option_text": "A", "is_correct": True}]}]},
    ).json()["id"]
    assert test_client.delete(f"/api/v1/assessments/{aid}", headers={"Authorization": f"Bearer {ib_tok}"}).status_code == 403


@pytest.mark.xfail(reason="BUG-006/007/008: Broken endpoints return HTTP 500", strict=False)
def test_qa_bug_broken_500_endpoints(test_client, db_session):
    world = _seed_multi_tenant_world(db_session)
    st_tok = _login(test_client, "QA-A-101", "Password@123!", is_enrollment=True)["access_token"]
    hdr = {"Authorization": f"Bearer {st_tok}"}
    assert test_client.get("/api/v1/auth/me/data-export", headers=hdr).status_code == 200
    assert test_client.post("/api/v1/assessments/practice/generate", headers=hdr, json={"topic": "Python", "num_questions": 5}).status_code == 200
    assert test_client.post("/api/v1/resume/analyze", headers=hdr, files={"file": ("cv.pdf", _make_pdf(), "application/pdf")}).status_code == 200
