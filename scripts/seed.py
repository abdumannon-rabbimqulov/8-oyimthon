"""Demo ma'lumotlar bilan bazani to'ldirish.

Ishga tushirish:
    python -m scripts.seed
    docker compose exec web python -m scripts.seed
"""

import asyncio
from datetime import date, timedelta

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.models.apply import Apply
from app.models.enums import ApplyStatus, EmploymentType, Role
from app.models.profile import CompanyProfile
from app.models.resume import Resume
from app.models.user import User
from app.models.vacancy import Vacancy

PASSWORD = "Parol123"

DEMO_USERS = [
    ("admin@jobify.uz", "Admin Adminov", Role.ADMIN, None),
    ("hr@jobify.uz", "Dilnoza Karimova", Role.HR, "Tashkent"),
    ("hr2@jobify.uz", "Bobur Aliyev", Role.HR, "Samarqand"),
    ("candidate@jobify.uz", "Ali Valiyev", Role.CANDIDATE, "Tashkent"),
    ("candidate2@jobify.uz", "Malika Rahimova", Role.CANDIDATE, "Samarqand"),
]

COMPANIES = {
    "hr@jobify.uz": {
        "name": "Jobify Tech",
        "description": "Zamonaviy veb va mobil yechimlar ishlab chiquvchi kompaniya.",
        "website": "https://jobify.uz",
        "city": "Tashkent",
    },
    "hr2@jobify.uz": {
        "name": "Silk Road Solutions",
        "description": "Fintech va e-commerce sohasida autsorsing xizmatlari.",
        "website": "https://silkroad.uz",
        "city": "Samarqand",
    },
}

VACANCIES = [
    {
        "company": "Jobify Tech",
        "title": "Python Backend Developer",
        "description": (
            "FastAPI va PostgreSQL asosida REST API ishlab chiqish. "
            "Mikroservis arxitekturasi bilan ishlash tajribasi ustunlik beradi."
        ),
        "requirements": "Python 3.11+, FastAPI, SQLAlchemy, PostgreSQL, Docker",
        "employment_type": EmploymentType.FULL_TIME,
        "salary_min": 8_000_000,
        "salary_max": 15_000_000,
        "city": "Tashkent",
        "deadline": date.today() + timedelta(days=30),
    },
    {
        "company": "Jobify Tech",
        "title": "Frontend Developer (React)",
        "description": "React va TypeScript yordamida foydalanuvchi interfeyslarini yaratish.",
        "requirements": "React 18, TypeScript, Redux Toolkit, REST API",
        "employment_type": EmploymentType.FULL_TIME,
        "salary_min": 5_000_000,
        "salary_max": 9_000_000,
        "city": "Tashkent",
        "deadline": date.today() + timedelta(days=45),
    },
    {
        "company": "Jobify Tech",
        "title": "QA Engineer (Intern)",
        "description": "Qo'lda va avtomatlashtirilgan testlash bo'yicha amaliyot dasturi.",
        "requirements": "Pytest, Selenium haqida boshlang'ich bilim",
        "employment_type": EmploymentType.INTERNSHIP,
        "salary_min": 2_000_000,
        "salary_max": 3_000_000,
        "city": "Tashkent",
        "deadline": date.today() + timedelta(days=15),
    },
    {
        "company": "Silk Road Solutions",
        "title": "DevOps Engineer",
        "description": "CI/CD quvurlarini qurish, Kubernetes klasterlarini boshqarish.",
        "requirements": "Docker, Kubernetes, GitLab CI, Terraform",
        "employment_type": EmploymentType.CONTRACT,
        "salary_min": 15_000_000,
        "salary_max": 25_000_000,
        "city": "Samarqand",
        "deadline": date.today() + timedelta(days=60),
    },
    {
        "company": "Silk Road Solutions",
        "title": "Data Analyst",
        "description": "SQL va Python yordamida biznes ko'rsatkichlarini tahlil qilish.",
        "requirements": "SQL, Python, Pandas",
        "employment_type": EmploymentType.PART_TIME,
        "salary_min": 6_000_000,
        "salary_max": 11_000_000,
        "city": "Samarqand",
        "deadline": date.today() + timedelta(days=20),
    },
]

RESUMES = {
    "candidate@jobify.uz": {
        "title": "Python Backend Developer",
        "summary": "3 yillik tajriba: FastAPI, Django, PostgreSQL.",
        "education": "TATU, Dasturiy injiniring, 2021",
        "experience": "Jobify Tech — Backend Developer (2022-2025)",
        "skills": "python, fastapi, postgresql, docker",
    },
    "candidate2@jobify.uz": {
        "title": "Frontend Developer",
        "summary": "React va TypeScript bo'yicha 2 yillik tajriba.",
        "education": "INHA University, Computer Science, 2023",
        "skills": "react, typescript",
    },
}


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        existing = await db.scalar(select(User).where(User.email == "admin@jobify.uz"))
        if existing is not None:
            print("Demo ma'lumotlar allaqachon mavjud — hech narsa qilinmadi.")
            return

        users: dict[str, User] = {}
        for email, full_name, role, city in DEMO_USERS:
            user = User(
                email=email,
                full_name=full_name,
                hashed_password=hash_password(PASSWORD),
                role=role,
                city=city,
            )
            db.add(user)
            users[email] = user
        await db.flush()

        companies: dict[str, CompanyProfile] = {}
        for email, data in COMPANIES.items():
            company = CompanyProfile(user_id=users[email].id, **data)
            db.add(company)
            companies[data["name"]] = company
        await db.flush()

        vacancies: list[Vacancy] = []
        for item in VACANCIES:
            data = dict(item)
            company_name = data.pop("company")
            vacancy = Vacancy(company_id=companies[company_name].id, **data)
            db.add(vacancy)
            vacancies.append(vacancy)

        resumes: dict[str, Resume] = {}
        for email, data in RESUMES.items():
            resume = Resume(candidate_id=users[email].id, **data)
            db.add(resume)
            resumes[email] = resume
        await db.flush()

        db.add(
            Apply(
                vacancy_id=vacancies[0].id,
                candidate_id=users["candidate@jobify.uz"].id,
                resume_id=resumes["candidate@jobify.uz"].id,
                cover_letter="Ushbu lavozimga juda qiziqaman.",
                status=ApplyStatus.PENDING,
            )
        )
        db.add(
            Apply(
                vacancy_id=vacancies[1].id,
                candidate_id=users["candidate2@jobify.uz"].id,
                resume_id=resumes["candidate2@jobify.uz"].id,
                status=ApplyStatus.REVIEWED,
            )
        )

        await db.commit()

    print("Demo ma'lumotlar yaratildi. Barcha akkauntlar uchun parol:", PASSWORD)
    for email, _, role, _city in DEMO_USERS:
        print(f"  {role.value:<10} {email}")


if __name__ == "__main__":
    asyncio.run(seed())
