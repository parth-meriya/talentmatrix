import io
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.student import Student
from app.auth.security import hash_password


def _login(test_client, email: str, password: str) -> str:
    res = test_client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def _seed_admin_and_student(db_session):
    sa = User(email="sa_b2@tm.com", password_hash=hash_password("Password@123!"), role="super_admin")
    inst = Institute(name="Batch2 Tech", domain="b2.edu", code="B2-01")
    db_session.add_all([sa, inst])
    db_session.flush()

    st_u = User(email="st_b2@b2.edu", password_hash=hash_password("Password@123!"), role="student")
    db_session.add(st_u)
    db_session.flush()

    st = Student(
        user_id=st_u.id,
        institute_id=inst.id,
        enrollment_number="B2-STU-1",
        full_name="Batch2 Student",
        current_cgpa=8.7,
        profile_status="approved",
        is_active=True,
    )
    db_session.add(st)
    db_session.commit()
    return sa, inst, st_u, st


def test_company_verification_lifecycle_and_unverified_gates(test_client, db_session):
    _seed_admin_and_student(db_session)
    sa_tok = _login(test_client, "sa_b2@tm.com", "Password@123!")
    sa_hdr = {"Authorization": f"Bearer {sa_tok}"}

    # Generate company code & register company (starts pending/unverified)
    code_res = test_client.post("/api/v1/admin/company-codes/generate", headers=sa_hdr, json={"target_company": "BetaCorp"})
    assert code_res.status_code == 200
    code = code_res.json()["code"]

    # Weak password rejected
    bad_reg = test_client.post("/api/v1/auth/register/recruiter", json={
        "full_name": "Rec Admin",
        "email": "admin@betacorp.com",
        "password": "123",
        "company_name": "BetaCorp",
        "company_registration_code": code,
    })
    assert bad_reg.status_code == 400

    # Valid registration
    reg = test_client.post("/api/v1/auth/register/recruiter", json={
        "full_name": "Rec Admin",
        "email": "admin@betacorp.com",
        "password": "Password@123!",
        "company_name": "BetaCorp",
        "company_registration_code": code,
        "contact_phone": "+91-9876543210",
    })
    assert reg.status_code == 200, reg.text
    rec_hdr = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Pending company CAN update profile & upload logo & upload verification doc
    prof = test_client.get("/api/v1/companies/profile", headers=rec_hdr)
    assert prof.status_code == 200
    assert prof.json()["verification_status"] == "pending"
    comp_id = prof.json()["id"]

    upd = test_client.put("/api/v1/companies/profile", headers=rec_hdr, json={"website": "https://betacorp.io", "industry": "Cloud"})
    assert upd.status_code == 200

    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    logo_res = test_client.post("/api/v1/companies/profile/logo", headers=rec_hdr, files={"file": ("logo.png", png_bytes, "image/png")})
    assert logo_res.status_code == 200, logo_res.text

    pdf_bytes = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"
    doc_res = test_client.post(
        "/api/v1/companies/documents/upload",
        headers=rec_hdr,
        files={"file": ("incorp.pdf", pdf_bytes, "application/pdf")},
        data={"title": "Incorporation Proof", "document_type": "Verification Document"},
    )
    assert doc_res.status_code == 200, doc_res.text

    # After uploading verification doc, status moves to under_review, still blocked from posting jobs
    prof2 = test_client.get("/api/v1/companies/profile", headers=rec_hdr).json()
    assert prof2["verification_status"] == "under_review"

    blocked_job = test_client.post("/api/v1/companies/jobs", headers=rec_hdr, json={"title": "Blocked Role"})
    assert blocked_job.status_code == 403

    # Super Admin lists & verifies BetaCorp
    companies_list = test_client.get("/api/v1/admin/companies?verification_status=under_review", headers=sa_hdr)
    assert companies_list.status_code == 200
    assert any(c["id"] == comp_id and c["documents_count"] == 1 for c in companies_list.json()["companies"])

    ver = test_client.patch(
        f"/api/v1/admin/companies/{comp_id}/verification",
        headers=sa_hdr,
        json={"verification_status": "verified", "verification_notes": "All docs verified"},
    )
    assert ver.status_code == 200
    assert ver.json()["is_verified"] is True

    # Now verified -> creating job succeeds
    ok_job = test_client.post("/api/v1/companies/jobs", headers=rec_hdr, json={"title": "Platform Engineer", "min_cgpa": 7.0})
    assert ok_job.status_code == 200

    # Super Admin suspends BetaCorp -> job creation blocked again
    susp = test_client.patch(
        f"/api/v1/admin/companies/{comp_id}/verification",
        headers=sa_hdr,
        json={"verification_status": "suspended", "verification_notes": "Compliance hold"},
    )
    assert susp.status_code == 200
    assert test_client.post("/api/v1/companies/jobs", headers=rec_hdr, json={"title": "After Suspend"}).status_code == 403


def test_recruiter_team_rbac_and_cross_company_isolation(test_client, db_session):
    _, _, st_u, _ = _seed_admin_and_student(db_session)
    sa_tok = _login(test_client, "sa_b2@tm.com", "Password@123!")
    sa_hdr = {"Authorization": f"Bearer {sa_tok}"}

    # Create Company A & Company B and verify both
    c1 = test_client.post("/api/v1/admin/company-codes/generate", headers=sa_hdr, json={"target_company": "AlphaCo"}).json()
    c2 = test_client.post("/api/v1/admin/company-codes/generate", headers=sa_hdr, json={"target_company": "GammaCo"}).json()
    r1 = test_client.post("/api/v1/auth/register/recruiter", json={
        "full_name": "Alpha Admin", "email": "admin@alphaco.com", "password": "Password@123!",
        "company_name": "AlphaCo", "company_registration_code": c1["code"]
    }).json()
    r2 = test_client.post("/api/v1/auth/register/recruiter", json={
        "full_name": "Gamma Admin", "email": "admin@gammaco.com", "password": "Password@123!",
        "company_name": "GammaCo", "company_registration_code": c2["code"]
    }).json()
    test_client.post(f"/api/v1/admin/company-codes/{c1['id']}/approve", headers=sa_hdr)
    test_client.post(f"/api/v1/admin/company-codes/{c2['id']}/approve", headers=sa_hdr)

    a_hdr = {"Authorization": f"Bearer {r1['access_token']}"}
    b_hdr = {"Authorization": f"Bearer {r2['access_token']}"}

    # Alpha Admin invites an Interviewer & Hiring Manager
    inv = test_client.post("/api/v1/companies/team", headers=a_hdr, json={
        "full_name": "Panel Interviewer",
        "email": "panel@alphaco.com",
        "password": "Password@123!",
        "company_role": "interviewer",
        "designation": "Staff Engineer"
    })
    assert inv.status_code == 200, inv.text
    member_id = inv.json()["id"]

    hm = test_client.post("/api/v1/companies/team", headers=a_hdr, json={
        "full_name": "Hiring Lead",
        "email": "hm@alphaco.com",
        "password": "Password@123!",
        "company_role": "hiring_manager",
        "designation": "Engineering Manager"
    })
    assert hm.status_code == 200

    int_hdr = {"Authorization": f"Bearer {_login(test_client, 'panel@alphaco.com', 'Password@123!')}"}
    hm_hdr = {"Authorization": f"Bearer {_login(test_client, 'hm@alphaco.com', 'Password@123!')}"}

    # Interviewer CANNOT create job, edit company profile, or manage team
    assert test_client.post("/api/v1/companies/jobs", headers=int_hdr, json={"title": "Denied"}).status_code == 403
    assert test_client.put("/api/v1/companies/profile", headers=int_hdr, json={"name": "Hijack"}).status_code == 403
    assert test_client.post("/api/v1/companies/team", headers=int_hdr, json={
        "full_name": "X", "email": "x@alphaco.com", "password": "Password@123!", "company_role": "interviewer"
    }).status_code == 403

    # Hiring Manager CAN create job, CANNOT edit company profile or add team members
    job_res = test_client.post("/api/v1/companies/jobs", headers=hm_hdr, json={"title": "Backend Engineer", "min_cgpa": 7.0})
    assert job_res.status_code == 200
    job_id = job_res.json()["job_id"]
    assert test_client.put("/api/v1/companies/profile", headers=hm_hdr, json={"name": "Hijack"}).status_code == 403

    # Student applies to AlphaCo job
    st_hdr = {"Authorization": f"Bearer {_login(test_client, 'st_b2@b2.edu', 'Password@123!')}"}
    app_res = test_client.post(f"/api/v1/companies/public/jobs/{job_id}/apply", headers=st_hdr, json={"job_post_id": job_id})
    assert app_res.status_code == 200
    app_id = app_res.json()["application_id"]

    # Cross-company IDOR blocked: GammaCo CANNOT submit feedback or issue offer on AlphaCo application
    assert test_client.post("/api/v1/companies/interviews/feedback", headers=b_hdr, json={
        "application_id": app_id, "technical_rating": 2.0, "overall_recommendation": "Reject"
    }).status_code == 403
    assert test_client.post("/api/v1/offers/issue", headers=b_hdr, json={
        "application_id": app_id, "salary_offered": 1.0, "offer_letter_url": "/static/offers/x.pdf"
    }).status_code == 403

    # AlphaCo Interviewer CAN submit interview feedback, CANNOT issue offer
    fb_ok = test_client.post("/api/v1/companies/interviews/feedback", headers=int_hdr, json={
        "application_id": app_id, "technical_rating": 9.0, "overall_recommendation": "Hire"
    })
    assert fb_ok.status_code == 200
    assert test_client.post("/api/v1/offers/issue", headers=int_hdr, json={
        "application_id": app_id, "salary_offered": 18.0, "offer_letter_url": "/static/offers/a.pdf"
    }).status_code == 403

    # Alpha Admin deactivates interviewer -> interviewer blocked
    assert test_client.delete(f"/api/v1/companies/team/{member_id}", headers=a_hdr).status_code == 200
    assert test_client.get("/api/v1/companies/jobs", headers=int_hdr).status_code == 403
