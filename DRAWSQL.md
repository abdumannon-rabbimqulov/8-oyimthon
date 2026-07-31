# Jobify — Ma'lumotlar bazasi sxemasi

5 ta jadval: `users`, `company_profiles`, `resumes`, `vacancies`, `applies`.

DrawSQL da diagramma yaratish uchun: [drawsql.app](https://drawsql.app) → yangi diagramma →
**Import** → **PostgreSQL** → quyidagi DDL ni joylashtiring.

## ERD

```mermaid
erDiagram
    USERS ||--o| COMPANY_PROFILES : "HR ning kompaniyasi"
    USERS ||--o{ RESUMES : "yaratadi"
    USERS ||--o{ APPLIES : "topshiradi"
    COMPANY_PROFILES ||--o{ VACANCIES : "joylaydi"
    VACANCIES ||--o{ APPLIES : "arizalar"
    RESUMES ||--o{ APPLIES : "biriktiriladi"

    USERS {
        int id PK
        varchar email UK
        varchar full_name
        varchar hashed_password
        varchar role "admin|hr|candidate"
        varchar phone
        varchar city
        bool is_active
        timestamptz created_at
    }
    COMPANY_PROFILES {
        int id PK
        int user_id FK,UK
        varchar name
        text description
        varchar website
        varchar city
        varchar logo
        timestamptz created_at
    }
    RESUMES {
        int id PK
        int candidate_id FK
        varchar title
        text summary
        text education
        text experience
        text skills
        varchar file_path
        timestamptz created_at
    }
    VACANCIES {
        int id PK
        int company_id FK
        varchar title
        text description
        text requirements
        varchar employment_type "full_time|part_time|contract|internship"
        int salary_min
        int salary_max
        varchar city
        date deadline
        bool is_active
        timestamptz created_at
    }
    APPLIES {
        int id PK
        int vacancy_id FK
        int candidate_id FK
        int resume_id FK
        text cover_letter
        varchar status "pending|reviewed|interview|accepted|rejected"
        timestamptz created_at
    }
```

## DDL

```sql
CREATE TABLE users (
    id               SERIAL PRIMARY KEY,
    email            VARCHAR(255) NOT NULL UNIQUE,
    full_name        VARCHAR(150) NOT NULL,
    hashed_password  VARCHAR(255) NOT NULL,
    role             VARCHAR(32)  NOT NULL DEFAULT 'candidate',
    phone            VARCHAR(32),
    city             VARCHAR(80),
    is_active        BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE company_profiles (
    id           SERIAL PRIMARY KEY,
    user_id      INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    name         VARCHAR(150) NOT NULL,
    description  TEXT,
    website      VARCHAR(255),
    city         VARCHAR(80),
    logo         VARCHAR(255),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE resumes (
    id            SERIAL PRIMARY KEY,
    candidate_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title         VARCHAR(150) NOT NULL,
    summary       TEXT,
    education     TEXT,
    experience    TEXT,
    skills        TEXT,
    file_path     VARCHAR(255),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE vacancies (
    id               SERIAL PRIMARY KEY,
    company_id       INTEGER NOT NULL REFERENCES company_profiles(id) ON DELETE CASCADE,
    title            VARCHAR(200) NOT NULL,
    description      TEXT NOT NULL,
    requirements     TEXT,
    employment_type  VARCHAR(32) NOT NULL DEFAULT 'full_time',
    salary_min       INTEGER,
    salary_max       INTEGER,
    city             VARCHAR(80),
    deadline         DATE,
    is_active        BOOLEAN NOT NULL DEFAULT TRUE,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE applies (
    id            SERIAL PRIMARY KEY,
    vacancy_id    INTEGER NOT NULL REFERENCES vacancies(id) ON DELETE CASCADE,
    candidate_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    resume_id     INTEGER REFERENCES resumes(id) ON DELETE SET NULL,
    cover_letter  TEXT,
    status        VARCHAR(32) NOT NULL DEFAULT 'pending',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_apply_vacancy_candidate UNIQUE (vacancy_id, candidate_id)
);
```

## Muhim cheklovlar

| Cheklov | Jadval | Maqsad |
|---|---|---|
| `uq_apply_vacancy_candidate` | `applies` | Bir nomzod bir vakansiyaga faqat **1 marta** ariza topshiradi |
| `user_id UNIQUE` | `company_profiles` | Bir HR foydalanuvchiga bitta kompaniya |
| `email UNIQUE` | `users` | Har bir email bir marta ro'yxatdan o'tadi |
| `ON DELETE CASCADE` | barcha bog'lanishlar | Foydalanuvchi o'chirilganda bog'liq yozuvlar ham o'chadi |
| `resume_id ON DELETE SET NULL` | `applies` | Resume o'chsa ham ariza tarixi saqlanadi |

## Izohlar

- Nomzodning telefon va shahar ma'lumoti alohida jadvalda emas, `users` da saqlanadi —
  nomzod uchun alohida profil jadvali kerak emas.
- `skills` vergul bilan ajratilgan matn (`"python, sql"`) sifatida saqlanadi.
- Vakansiya o'chirilganda yozuv bazadan o'chmaydi, `is_active = false` bo'ladi (soft delete).
