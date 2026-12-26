"""
Idempotent realistic enterprise data seeder for TalentMatrix AI.
Connects Institutes -> Departments -> Students -> Skills/Projects/Resumes/Verification
-> Assessments/Scores -> Placement Drives -> Verified Companies/Jobs/Applications/Offers.
"""
import os
import sys
import random
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.database.connection import SessionLocal
import app.models  # noqa: F401
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.student import Department, Student, Project, Skill
from app.models.resume import Resume
from app.models.assessment import Assessment, Question, Option, Score
from app.models.workflow import PlacementDrive, PlacementApplication, Interview, VerificationScore
from app.models.company import Company, CompanyUser, JobPost, JobApplication, HiringPipelineStage, AICandidateMatch
from app.models.enterprise import (
    TalentPool, TalentPoolCandidate, InterviewFeedback,
    RecruitmentEvent, DigitalOffer, SystemAuditLog
)
from app.models.log import Notification, AuditLog
from app.auth.security import hash_password
from app.services.verification_engine import calculate_verification_score


DEPT_NAMES = [
    "Computer Science & Engineering",
    "Information Technology",
    "Artificial Intelligence & Data Science",
    "Electronics & Communication",
]

TECH_STUDENTS = [
    ("EN102", "Riya Sharma", "riya.sharma@technology.edu", "Computer Science & Engineering", 9.15, "approved", ["Python", "React", "FastAPI", "PostgreSQL", "Docker"]),
    ("EN103", "Arjun Mehta", "arjun.mehta@technology.edu", "Computer Science & Engineering", 8.75, "approved", ["Java", "Spring Boot", "SQL", "Microservices", "Git"]),
    ("EN104", "Sneha Iyer", "sneha.iyer@technology.edu", "Information Technology", 9.30, "approved", ["TypeScript", "Next.js", "Node.js", "MongoDB", "Tailwind CSS"]),
    ("EN105", "Kabir Verma", "kabir.verma@technology.edu", "Artificial Intelligence & Data Science", 8.60, "approved", ["Python", "Machine Learning", "TensorFlow", "SQL", "Pandas"]),
    ("EN106", "Neha Kulkarni", "neha.kulkarni@technology.edu", "Information Technology", 8.40, "approved", ["React", "JavaScript", "Python", "REST APIs", "Git"]),
    ("EN107", "Vikram Nair", "vikram.nair@technology.edu", "Electronics & Communication", 7.95, "approved", ["C++", "Python", "Embedded Systems", "SQL", "Linux"]),
    ("EN108", "Anjali Desai", "anjali.desai@technology.edu", "Computer Science & Engineering", 9.05, "approved", ["Python", "FastAPI", "React", "AWS", "Redis"]),
    ("EN109", "Rohan Kapoor", "rohan.kapoor@technology.edu", "Artificial Intelligence & Data Science", 8.20, "approved", ["Python", "PyTorch", "Scikit-Learn", "SQL", "FastAPI"]),
    ("EN110", "Pooja Joshi", "pooja.joshi@technology.edu", "Information Technology", 7.80, "approved", ["HTML", "CSS", "JavaScript", "React", "Node.js"]),
    ("EN111", "Siddharth Rao", "siddharth.rao@technology.edu", "Computer Science & Engineering", 8.55, "approved", ["Go", "Docker", "Kubernetes", "PostgreSQL", "Linux"]),
    ("EN112", "Meera Nair", "meera.nair@technology.edu", "Computer Science & Engineering", 8.90, "pending", ["Python", "Django", "PostgreSQL", "React"]),
    ("EN113", "Devansh Trivedi", "devansh.trivedi@technology.edu", "Information Technology", 7.65, "pending", ["Java", "SQL", "Spring", "Git"]),
]

PROJECT_TEMPLATES = [
    ("Distributed Task Queue & Analytics Engine", "Built an event-driven job scheduler and telemetry dashboard using FastAPI, PostgreSQL, and React."),
    ("AI Resume Screener & Career Matcher", "Implemented NLP skill extraction, semantic similarity matching, and automated feedback scoring."),
    ("Real-Time Campus Placement Portal", "Engineered role-based dashboards, WebSocket notifications, and automated PDF offer letter generation."),
    ("Cloud Telemetry & Anomaly Monitor", "Created REST APIs, anomaly alerts, and interactive Recharts visualizations with 99.9% uptime."),
]


def _ensure_departments(db, institute: Institute) -> dict:
    dept_map = {}
    for name in DEPT_NAMES:
        d = db.query(Department).filter(Department.institute_id == institute.id, Department.name == name).first()
        if not d:
            d = Department(institute_id=institute.id, name=name)
            db.add(d)
            db.flush()
        dept_map[name] = d
    return dept_map


def _map_branch_to_dept(branch: str, dept_map: dict) -> Department:
    b = (branch or "").lower()
    if "ai" in b or "data" in b:
        return dept_map["Artificial Intelligence & Data Science"]
    if "it" in b or "information" in b:
        return dept_map["Information Technology"]
    if "ec" in b or "electron" in b:
        return dept_map["Electronics & Communication"]
    return dept_map["Computer Science & Engineering"]


def _ensure_student_artifacts(db, student: Student, skill_names: list, approve_resume: bool = True):
    existing_skills = {s.name.lower() for s in db.query(Skill).filter(Skill.student_id == student.id).all()}
    for idx, sk in enumerate(skill_names):
        if sk.lower() not in existing_skills:
            db.add(Skill(
                student_id=student.id,
                name=sk,
                proficiency="expert" if idx < 2 else "intermediate"
            ))

    if db.query(Project).filter(Project.student_id == student.id).count() == 0:
        p1, p2 = random.sample(PROJECT_TEMPLATES, 2)
        slug = (student.enrollment_number or f"stu{student.id}").lower()
        db.add(Project(student_id=student.id, title=p1[0], description=p1[1], url=f"https://github.com/talentmatrix-demo/{slug}-core"))
        db.add(Project(student_id=student.id, title=p2[0], description=p2[1], url=f"https://github.com/talentmatrix-demo/{slug}-ui"))

    if db.query(Resume).filter(Resume.student_id == student.id).count() == 0:
        ats = round(min(96.0, max(72.0, (student.current_cgpa or 8.0) * 9.5)), 1)
        db.add(Resume(
            student_id=student.id,
            file_url=f"/static/resumes/{student.enrollment_number}_resume.pdf",
            file_name=f"{student.enrollment_number}_resume.pdf",
            file_type="pdf",
            version_number=1,
            status="approved" if approve_resume else "pending",
            is_active=True,
            review_rating=4.5 if approve_resume else None,
            review_feedback="Verified academic achievements, strong technical skills, and clear project impact." if approve_resume else None,
            checklist={"formatting": True, "projects": True, "skills": True, "experience": True, "education": True},
            parsed_data={
                "ats_score": ats,
                "overall_score": ats,
                "skills": skill_names,
                "summary": f"{student.full_name} — {student.branch or 'CSE'} candidate with {student.current_cgpa} CGPA.",
            },
        ))
    db.flush()
    calculate_verification_score(db, student.id)


def run_seed():
    db = SessionLocal()
    try:
        pw_hash = hash_password("password123")
        now = datetime.now(timezone.utc)

        institutes = db.query(Institute).order_by(Institute.id.asc()).all()
        if not institutes:
            print("No institutes found in database. Start backend once to initialize baseline seed.")
            return

        primary_inst = db.query(Institute).filter(Institute.code == "TECH-01").first() or institutes[0]

        # 1. Departments + backfill existing students across ALL institutes
        inst_depts = {}
        for inst in institutes:
            if not inst.code:
                inst.code = f"INST-{inst.id:03d}"
            dmap = _ensure_departments(db, inst)
            inst_depts[inst.id] = dmap

            # Connect any unlinked students in this institute to departments + realistic profile details
            existing_stus = db.query(Student).filter(Student.institute_id == inst.id).order_by(Student.id.asc()).all()
            for idx, st in enumerate(existing_stus):
                if not st.branch:
                    st.branch = DEPT_NAMES[idx % len(DEPT_NAMES)]
                if not st.course:
                    st.course = "B.Tech " + st.branch
                if not st.department_id:
                    st.department_id = _map_branch_to_dept(st.branch, dmap).id
                if not st.passing_year:
                    st.passing_year = st.graduation_year or 2026
                if not st.graduation_year:
                    st.graduation_year = st.passing_year
                if not st.city:
                    st.city = "Rajkot" if "gardi" in inst.name.lower() else "Bengaluru"
                if not st.state:
                    st.state = "Gujarat" if "gardi" in inst.name.lower() else "Karnataka"
                if not st.country:
                    st.country = "India"
                # Approve top batch & keep a few pending for admin review workflows
                if st.profile_status == "pending" and idx < 45:
                    st.profile_status = "approved"
                    st.is_active = True

            # Enrich up to 15 approved students per existing institute with Skills, Projects, Resumes
            approved_stus = [s for s in existing_stus if s.profile_status == "approved"][:15]
            default_skill_sets = [
                ["Python", "FastAPI", "React", "PostgreSQL", "Docker"],
                ["Java", "Spring Boot", "MySQL", "JavaScript", "Git"],
                ["TypeScript", "Next.js", "Node.js", "Tailwind CSS", "SQL"],
                ["Python", "Machine Learning", "Pandas", "SQL", "Scikit-Learn"],
            ]
            for i, st in enumerate(approved_stus):
                _ensure_student_artifacts(db, st, default_skill_sets[i % len(default_skill_sets)], approve_resume=(i < 12))

        # 2. Seed rich cohort of connected students for Institute of Technology (TECH-01)
        tech_dmap = inst_depts[primary_inst.id]
        for idx, (eno, full_name, email, branch, cgpa, pstatus, skills) in enumerate(TECH_STUDENTS):
            st = db.query(Student).filter(Student.enrollment_number == eno).first()
            if not st:
                user = db.query(User).filter(User.email == email).first()
                if not user:
                    user = User(
                        email=email,
                        username=full_name,
                        password_hash=pw_hash,
                        role="student",
                        is_active=True,
                        is_email_verified=True,
                    )
                    db.add(user)
                    db.flush()
                dept = tech_dmap[branch]
                st = Student(
                    user_id=user.id,
                    institute_id=primary_inst.id,
                    department_id=dept.id,
                    enrollment_number=eno,
                    student_id_number=f"STU-2026-{idx + 10}",
                    roll_number=f"CS{idx + 10:03d}",
                    branch=branch,
                    division="A" if idx % 2 == 0 else "B",
                    passing_year=2026,
                    graduation_year=2026,
                    full_name=full_name,
                    current_cgpa=cgpa,
                    course=f"B.Tech {branch}",
                    semester="7th Semester",
                    city="Bengaluru",
                    state="Karnataka",
                    country="India",
                    github_url=f"https://github.com/{eno.lower()}-dev",
                    linkedin_url=f"https://linkedin.com/in/{eno.lower()}",
                    certifications=["AWS Cloud Practitioner", "Python Backend Specialist"] if idx % 2 == 0 else ["Full-Stack Web Certification"],
                    internship_details=[{"company": "StartupLabs", "role": "Software Intern", "months": 3}] if idx < 5 else [],
                    profile_status=pstatus,
                    is_active=True,
                )
                db.add(st)
                db.flush()
            _ensure_student_artifacts(db, st, skills, approve_resume=(pstatus == "approved" and idx < 9))

        db.commit()

        # 3. Seed Assessments + Student Scores per Institute
        assessment_specs = [
            (
                "Full-Stack & Backend Readiness Exam",
                "Technical",
                30,
                [
                    ("Which HTTP status code indicates a resource was successfully created?", "Programming", [("201 Created", True), ("204 No Content", False), ("403 Forbidden", False), ("422 Unprocessable", False)]),
                    ("Which SQL clause filters grouped aggregation results?", "DBMS", [("HAVING", True), ("WHERE", False), ("ORDER BY", False), ("DISTINCT", False)]),
                    ("In FastAPI, what handles dependency injection cleanly?", "Programming", [("Depends()", True), ("Inject()", False), ("SessionLocal()", False), ("Router()", False)]),
                    ("Which React hook triggers side effects after render?", "Programming", [("useEffect", True), ("useMemo", False), ("useRef", False), ("useReducer", False)]),
                ],
            ),
            (
                "DSA, Databases & System Design Mock",
                "Aptitude",
                25,
                [
                    ("What is the average time complexity of hash table lookup?", "Programming", [("O(1)", True), ("O(log n)", False), ("O(n)", False), ("O(n log n)", False)]),
                    ("Which PostgreSQL index structure is default for equality/range queries?", "DBMS", [("B-Tree", True), ("Hash Only", False), ("GIN", False), ("BRIN", False)]),
                    ("What does ACID 'I' stand for?", "DBMS", [("Isolation", True), ("Integration", False), ("Indexing", False), ("Immutability", False)]),
                ],
            ),
        ]

        for inst in institutes:
            inst_assessments = []
            for title, category, limit_mins, qlist in assessment_specs:
                assess = db.query(Assessment).filter(Assessment.institute_id == inst.id, Assessment.title == title).first()
                if not assess:
                    assess = Assessment(
                        institute_id=inst.id,
                        title=title,
                        description=f"Official placement evaluation for {inst.name} candidates.",
                        category=category,
                        time_limit=limit_mins,
                        pass_cutoff_percentage=60.0,
                        total_questions=len(qlist),
                        is_published=True,
                    )
                    db.add(assess)
                    db.flush()
                    for q_text, q_cat, opts in qlist:
                        q = Question(assessment_id=assess.id, question_text=q_text, question_type="mcq", category=q_cat, points=25)
                        db.add(q)
                        db.flush()
                        for opt_text, is_corr in opts:
                            db.add(Option(question_id=q.id, option_text=opt_text, is_correct=is_corr))
                inst_assessments.append(assess)

            inst_students = db.query(Student).filter(Student.institute_id == inst.id, Student.profile_status == "approved").limit(12).all()
            for idx, st in enumerate(inst_students):
                for a_idx, assess in enumerate(inst_assessments):
                    existing_score = db.query(Score).filter(Score.student_id == st.id, Score.assessment_id == assess.id).first()
                    if not existing_score:
                        max_m = float(max(1, assess.total_questions) * 25)
                        correct_n = max(1, assess.total_questions - ((idx + a_idx) % 2))
                        marks = float(correct_n * 25)
                        db.add(Score(
                            student_id=st.id,
                            assessment_id=assess.id,
                            marks_obtained=marks,
                            max_marks=max_m,
                            time_taken_seconds=420 + idx * 35,
                            correct_answers=correct_n,
                        ))
                calculate_verification_score(db, st.id)

        # 4. Seed Campus Placement Drives + Applications + Interviews per Institute
        drive_specs = [
            ("TechCorp Innovations", "TechCorp Campus Drive 2026", "Software Engineer", 10.5, "Bengaluru", 7.5),
            ("CloudNova Systems", "CloudNova Platform Hiring", "Cloud & DevOps Engineer", 12.0, "Hyderabad", 8.0),
            ("FinEdge Analytics", "FinEdge Quantitative Hiring", "Data & ML Analyst", 9.0, "Pune", 7.0),
        ]
        for inst in institutes:
            inst_students = db.query(Student).filter(Student.institute_id == inst.id, Student.profile_status == "approved").limit(8).all()
            for d_idx, (comp_name, d_title, role_title, lpa, loc, min_cgpa) in enumerate(drive_specs):
                drive = db.query(PlacementDrive).filter(PlacementDrive.institute_id == inst.id, PlacementDrive.title == d_title).first()
                if not drive:
                    drive = PlacementDrive(
                        institute_id=inst.id,
                        company_name=comp_name,
                        title=d_title,
                        description=f"On-campus placement drive with {comp_name} for {inst.name} graduating batch.",
                        role_title=role_title,
                        package_lpa=lpa,
                        location=loc,
                        employment_type="Full-Time",
                        min_cgpa=min_cgpa,
                        min_verification_score=50.0,
                        passing_year=2026,
                        eligible_departments=DEPT_NAMES[:3],
                        skills_required=["Python", "SQL", "React"],
                        deadline=now + timedelta(days=30),
                        status="active",
                    )
                    db.add(drive)
                    db.flush()

                for s_idx, st in enumerate(inst_students[:5]):
                    if (st.current_cgpa or 0) < min_cgpa:
                        continue
                    pa = db.query(PlacementApplication).filter(PlacementApplication.drive_id == drive.id, PlacementApplication.student_id == st.id).first()
                    if not pa:
                        stage = ["shortlisted", "interview_scheduled", "selected", "applied", "under_review"][(d_idx + s_idx) % 5]
                        res = db.query(Resume).filter(Resume.student_id == st.id).first()
                        pa = PlacementApplication(
                            drive_id=drive.id,
                            student_id=st.id,
                            resume_id=res.id if res else None,
                            status=stage,
                            interview_date=now + timedelta(days=3 + s_idx) if stage in ("interview_scheduled", "selected") else None,
                            salary_offered=lpa if stage == "selected" else 0.0,
                            notes="Verified candidate shortlisted through campus placement workflow.",
                        )
                        db.add(pa)
                        db.flush()
                        if stage == "interview_scheduled":
                            db.add(Interview(
                                application_id=pa.id,
                                drive_id=drive.id,
                                student_id=st.id,
                                interview_type="Technical",
                                meeting_link="https://meet.talentmatrix.ai/campus-tech-panel",
                                scheduled_at=now + timedelta(days=3 + s_idx),
                                status="scheduled",
                            ))

        db.commit()

        # 5. Seed Verified Companies, Team Members, Job Posts, Job Applications, Matches, Pools, Offers
        techcorp = db.query(Company).filter(Company.name == "TechCorp Innovations").first()
        if techcorp:
            techcorp.is_verified = True
            techcorp.verification_status = "verified"
            techcorp.contact_email = techcorp.contact_email or "hr@techcorp.example.com"
            techcorp.contact_phone = techcorp.contact_phone or "+91-80-4120-9000"
            techcorp.description = techcorp.description or "Enterprise AI & Cloud SaaS engineering partner hiring full-stack and ML talent."

        cloudnova = db.query(Company).filter(Company.name == "CloudNova Systems").first()
        if not cloudnova:
            cloudnova = Company(
                name="CloudNova Systems",
                industry="Cloud Infrastructure",
                website="https://cloudnova.example.com",
                headquarters_city="Hyderabad",
                headquarters_state="Telangana",
                headquarters_country="India",
                company_size="51-200",
                contact_email="talent@cloudnova.example.com",
                contact_phone="+91-40-2211-8899",
                description="High-reliability distributed infrastructure & developer tooling startup.",
                is_verified=True,
                verification_status="verified",
                is_active=True,
            )
            db.add(cloudnova)
            db.flush()

            cn_user = db.query(User).filter(User.email == "recruiter@cloudnova.com").first()
            if not cn_user:
                cn_user = User(email="recruiter@cloudnova.com", username="Ananya CloudNova", password_hash=pw_hash, role="recruiter", is_active=True)
                db.add(cn_user)
                db.flush()
            db.add(CompanyUser(
                user_id=cn_user.id,
                company_id=cloudnova.id,
                company_role="company_admin",
                designation="VP Talent",
                department="People Ops",
                is_primary_contact=True,
                is_active=True,
            ))

        db.flush()

        # Add team members under TechCorp if absent
        if techcorp:
            for m_email, m_name, m_role, m_desig in [
                ("hm@techcorp.com", "Karan TechCorp", "hiring_manager", "Engineering Manager"),
                ("interviewer@techcorp.com", "Divya TechCorp", "interviewer", "Staff Software Engineer"),
            ]:
                if not db.query(User).filter(User.email == m_email).first():
                    mu = User(email=m_email, username=m_name, password_hash=pw_hash, role="recruiter", is_active=True)
                    db.add(mu)
                    db.flush()
                    db.add(CompanyUser(
                        user_id=mu.id,
                        company_id=techcorp.id,
                        company_role=m_role,
                        designation=m_desig,
                        department="Engineering",
                        is_primary_contact=False,
                        is_active=True,
                    ))

        # Seed JobPosts for both companies
        companies_jobs = [
            (techcorp, [
                ("Full-Stack Software Engineer", "Full-Time", "Engineering", "Bengaluru", False, 9.0, 14.0, ["Python", "React", "FastAPI", "PostgreSQL"], ["TypeScript", "Docker"], 7.5, "hybrid", 4),
                ("AI / ML Backend Intern", "Internship", "AI Research", "Remote", True, 0.0, 0.0, ["Python", "Machine Learning", "SQL"], ["PyTorch"], 7.5, "remote", 6),
                ("Platform Backend Developer", "Full-Time", "Platform", "Bengaluru", False, 10.0, 16.0, ["Python", "PostgreSQL", "Docker", "Redis"], ["Kubernetes"], 7.8, "onsite", 3),
            ]),
            (cloudnova, [
                ("Cloud Reliability Engineer", "Full-Time", "Infrastructure", "Hyderabad", False, 11.0, 15.0, ["Go", "Docker", "Kubernetes", "Linux"], ["AWS"], 7.5, "hybrid", 3),
                ("Frontend Product Engineer", "Full-Time", "Product", "Remote", True, 8.5, 12.5, ["React", "TypeScript", "Next.js", "Tailwind CSS"], ["GraphQL"], 7.0, "remote", 2),
            ]),
        ]

        all_approved_students = db.query(Student).filter(Student.profile_status == "approved").order_by(Student.id.asc()).all()
        recruiter_admin_user = db.query(User).filter(User.email == "recruiter@techcorp.com").first()

        for comp, job_defs in companies_jobs:
            if not comp:
                continue
            comp_owner = db.query(CompanyUser).filter(CompanyUser.company_id == comp.id).first()
            owner_uid = comp_owner.user_id if comp_owner else (recruiter_admin_user.id if recruiter_admin_user else None)
            created_jobs = []
            for jtitle, rtype, dept, loc, is_rem, smin, smax, req_sk, pref_sk, mcgpa, wmode, vac in job_defs:
                jp = db.query(JobPost).filter(JobPost.company_id == comp.id, JobPost.title == jtitle).first()
                if not jp:
                    jp = JobPost(
                        company_id=comp.id,
                        created_by_user_id=owner_uid,
                        title=jtitle,
                        description=f"Join {comp.name} as a {jtitle}. Build scalable systems alongside senior engineers.",
                        role_type=rtype,
                        department=dept,
                        location=loc,
                        is_remote=is_rem,
                        work_mode=wmode,
                        vacancies=vac,
                        salary_min=smin if rtype != "Internship" else None,
                        salary_max=smax if rtype != "Internship" else None,
                        stipend_amount=35000.0 if rtype == "Internship" else None,
                        skills_required=req_sk,
                        preferred_skills=pref_sk,
                        min_cgpa=mcgpa,
                        eligible_branches=DEPT_NAMES,
                        eligible_passing_years=[2026, 2027],
                        application_deadline=now + timedelta(days=45),
                        status="published",
                        is_featured=True,
                    )
                    db.add(jp)
                    db.flush()
                created_jobs.append(jp)

            # Seed applications & AI match scores for first 8 approved students across institutes
            if created_jobs and comp.id == techcorp.id:
                stages_cycle = ["joined", "offer", "interview", "shortlisted", "applied", "screening"]
                for s_idx, st in enumerate(all_approved_students[:10]):
                    jp = created_jobs[s_idx % len(created_jobs)]
                    existing_app = db.query(JobApplication).filter(JobApplication.job_post_id == jp.id, JobApplication.student_id == st.id).first()
                    if not existing_app:
                        stage = stages_cycle[s_idx % len(stages_cycle)]
                        res = db.query(Resume).filter(Resume.student_id == st.id).first()
                        match_score = round(min(97.0, 74.0 + (st.current_cgpa or 7.5) * 2.1), 1)
                        japp = JobApplication(
                            job_post_id=jp.id,
                            student_id=st.id,
                            resume_id=res.id if res else None,
                            cover_letter=f"Excited to apply for {jp.title} at {comp.name} from {st.institute.name if st.institute else 'Campus'}.",
                            current_stage=stage,
                            ai_match_score=match_score,
                            recruiter_notes="Strong technical profile verified by campus.",
                        )
                        db.add(japp)
                        db.flush()

                        db.add(HiringPipelineStage(
                            application_id=japp.id,
                            stage_name=stage,
                            stage_order=1,
                            status="passed",
                            reviewer_user_id=owner_uid,
                            feedback="Progressed through automated + recruiter evaluation.",
                            score=match_score,
                            completed_at=now,
                        ))

                        if not db.query(AICandidateMatch).filter(AICandidateMatch.job_post_id == jp.id, AICandidateMatch.student_id == st.id).first():
                            db.add(AICandidateMatch(
                                job_post_id=jp.id,
                                student_id=st.id,
                                overall_score=match_score,
                                skill_match_score=round(match_score - 2.0, 1),
                                experience_score=78.0,
                                education_score=90.0,
                                resume_quality_score=86.0,
                                cgpa_score=min(100.0, round((st.current_cgpa or 8.0) * 10.0, 1)),
                                recommendation="Strong Match" if match_score >= 85 else "Good Fit",
                                breakdown={"matched_skills": jp.skills_required[:3], "missing_skills": []},
                            ))

                        if stage == "interview" and owner_uid:
                            db.add(InterviewFeedback(
                                application_id=japp.id,
                                interviewer_user_id=owner_uid,
                                technical_rating=8.7,
                                communication_rating=8.5,
                                problem_solving_rating=8.8,
                                overall_recommendation="Strong Hire",
                                comments="Solid API architecture & SQL optimization skills.",
                                ai_summary="High technical proficiency and clear engineering communication.",
                            ))

                        if stage in ("offer", "joined"):
                            if not db.query(DigitalOffer).filter(DigitalOffer.application_id == japp.id).first():
                                db.add(DigitalOffer(
                                    application_id=japp.id,
                                    student_id=st.id,
                                    job_post_id=jp.id,
                                    company_id=comp.id,
                                    offer_letter_url=f"/static/offers/{st.enrollment_number}_{jp.id}.pdf",
                                    salary_offered=float(jp.salary_max or 12.0),
                                    joining_date=now + timedelta(days=60),
                                    status="accepted" if stage == "joined" else "pending",
                                    accepted_at=now if stage == "joined" else None,
                                    joining_instructions="Submit verified transcripts & government ID before onboarding.",
                                ))

                # Talent Pool & Calendar Event for TechCorp
                pool = db.query(TalentPool).filter(TalentPool.company_id == comp.id, TalentPool.name == "2026 Top Campus Engineers").first()
                if not pool:
                    pool = TalentPool(
                        company_id=comp.id,
                        created_by_user_id=owner_uid,
                        name="2026 Top Campus Engineers",
                        description="Verified candidates across partner campuses with 8.0+ CGPA.",
                        tags=["Python", "React", "FastAPI", "Verified"],
                    )
                    db.add(pool)
                    db.flush()
                    for st in all_approved_students[:5]:
                        db.add(TalentPoolCandidate(
                            talent_pool_id=pool.id,
                            student_id=st.id,
                            notes="Top verification & assessment scorer.",
                            is_favorite=True,
                            tags=["Campus Top Tier"],
                        ))

                if db.query(RecruitmentEvent).filter(RecruitmentEvent.company_id == comp.id).count() == 0:
                    db.add(RecruitmentEvent(
                        company_id=comp.id,
                        created_by_user_id=owner_uid,
                        title="TechCorp Technical Panel — Batch 2026",
                        event_type="Interview",
                        start_time=now + timedelta(days=2, hours=2),
                        end_time=now + timedelta(days=2, hours=4),
                        location_or_link="https://meet.talentmatrix.ai/techcorp-panel",
                        description="Technical & system design interviews for shortlisted campus engineers.",
                        student_ids=[s.id for s in all_approved_students[:4]],
                    ))

        # Audit log entry
        db.add(SystemAuditLog(
            user_email="system@talentmatrix.ai",
            user_role="super_admin",
            action="ENTERPRISE_DATA_SEEDED",
            resource_type="Platform",
            new_value={"institutes": len(institutes), "seeded_students": len(TECH_STUDENTS)},
        ))
        db.commit()

        print("=== REAL CONNECTED DATA SEEDED SUCCESSFULLY ===")
        for inst in db.query(Institute).order_by(Institute.id.asc()).all():
            sc = db.query(Student).filter(Student.institute_id == inst.id).count()
            ap = db.query(Student).filter(Student.institute_id == inst.id, Student.profile_status == "approved").count()
            dc = db.query(Department).filter(Department.institute_id == inst.id).count()
            dr = db.query(PlacementDrive).filter(PlacementDrive.institute_id == inst.id).count()
            ac = db.query(Assessment).filter(Assessment.institute_id == inst.id).count()
            print(f"  Inst #{inst.id} {inst.name} ({inst.code}): {sc} students ({ap} approved), {dc} depts, {ac} assessments, {dr} drives")
        print("Totals -> Companies:", db.query(Company).count(), "| Jobs:", db.query(JobPost).count(), "| JobApps:", db.query(JobApplication).count(), "| Offers:", db.query(DigitalOffer).count(), "| Skills:", db.query(Skill).count(), "| Projects:", db.query(Project).count(), "| Resumes:", db.query(Resume).count())
    except Exception as exc:
        db.rollback()
        print("SEED ERROR:", exc)
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
