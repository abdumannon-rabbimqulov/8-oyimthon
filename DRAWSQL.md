# Jobify — Database Design (DrawSQL)

Bu fayl [drawsql.app](https://drawsql.app) da diagramma yaratish uchun tayyor. DrawSQL da
yangi diagramma ochib → **Import** → **PostgreSQL** → quyidagi DDL ni joylashtiring.

## ERD (mermaid)

```mermaid
erDiagram
    USERS ||--o| CANDIDATE_PROFILES : "1:1"
    USERS ||--o| COMPANY_PROFILES : "1:1"
    USERS ||--o{ RESUMES : "yaratadi"
    USERS ||--o{ APPLIES : "topshiradi"
    USERS ||--o{ FAVORITES : "saqlaydi"
    USERS ||--o{ NOTIFICATIONS : "oladi"
    USERS ||--o{ REFRESH_TOKENS : "sessiyalar"
    COMPANY_PROFILES ||--o{ VACANCIES : "joylaydi"
    VACANCIES ||--o{ APPLIES : "arizalar"
    VACANCIES ||--o{ FAVORITES : "sevimlilar"
    RESUMES ||--o{ APPLIES : "biriktiriladi"

    USERS {
        int id PK
        varchar email UK
        varchar full_name
        varchar hashed_password
        varchar role "admin|hr|candidate"
        bool is_active
        bool is_blocked
        timestamptz created_at
        timestamptz updated_at
    }
    CANDIDATE_PROFILES {
        int id PK
        int user_id FK,UK
        varchar phone
        date birth_date
        varchar country
        varchar city
        text bio
        varchar position
        int experience_years
        jsonb skills
        varchar avatar
        varchar linkedin
        varchar github
        varchar telegram
    }
    COMPANY_PROFILES {
        int id PK
        int user_id FK,UK
        varchar name
        text description
        varchar website
        varchar industry
        varchar company_size
        int founded_year
        varchar logo
        varchar country
        varchar city
        varchar phone
        bool is_verified
    }
    RESUMES {
        int id PK
        int candidate_id FK
        varchar title
        text summary
        text education
        text experience
        jsonb skills
        bool is_primary
        varchar file_path
        varchar file_name
        int file_size
    }
    VACANCIES {
        int id PK
        int company_id FK
        varchar title
        text description
        text requirements
        text responsibilities
        varchar employment_type
        varchar work_mode
        varchar experience_level
        int salary_min
        int salary_max
        varchar currency
        varchar country
        varchar city
        jsonb skills
        date deadline
        bool is_active
        int views_count
    }
    APPLIES {
        int id PK
        int vacancy_id FK
        int candidate_id FK
        int resume_id FK
        text cover_letter
        varchar status "pending|reviewed|interview|accepted|rejected"
        text hr_note
    }
    FAVORITES {
        int id PK
        int user_id FK
        int vacancy_id FK
    }
    NOTIFICATIONS {
        int id PK
        int user_id FK
        varchar title
        text message
        varchar type
        varchar link
        bool is_read
    }
    REFRESH_TOKENS {
        int id PK
        int user_id FK
        varchar token UK
        timestamptz expires_at
        bool revoked
    }
```

## DrawSQL uchun DDL

```sql
CREATE TABLE users (
    id               SERIAL PRIMARY KEY,
    email            VARCHAR(255) NOT NULL UNIQUE,
    full_name        VARCHAR(150) NOT NULL,
    hashed_password  VARCHAR(255) NOT NULL,
    role             VARCHAR(32)  NOT NULL DEFAULT 'candidate',
    is_active        BOOLEAN      NOT NULL DEFAULT TRUE,
    is_blocked       BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE refresh_tokens (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token       VARCHAR(512) NOT NULL UNIQUE,
    expires_at  TIMESTAMPTZ  NOT NULL,
    revoked     BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE candidate_profiles (
    id                SERIAL PRIMARY KEY,
    user_id           INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    phone             VARCHAR(32),
    birth_date        DATE,
    country           VARCHAR(80),
    city              VARCHAR(80),
    address           VARCHAR(255),
    bio               TEXT,
    position          VARCHAR(120),
    experience_years  INTEGER NOT NULL DEFAULT 0,
    skills            JSONB   NOT NULL DEFAULT '[]',
    avatar            VARCHAR(255),
    linkedin          VARCHAR(255),
    github            VARCHAR(255),
    telegram          VARCHAR(255),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE company_profiles (
    id            SERIAL PRIMARY KEY,
    user_id       INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    name          VARCHAR(150) NOT NULL,
    description   TEXT,
    website       VARCHAR(255),
    industry      VARCHAR(120),
    company_size  VARCHAR(50),
    founded_year  INTEGER,
    logo          VARCHAR(255),
    country       VARCHAR(80),
    city          VARCHAR(80),
    address       VARCHAR(255),
    phone         VARCHAR(32),
    is_verified   BOOLEAN NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE resumes (
    id            SERIAL PRIMARY KEY,
    candidate_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title         VARCHAR(150) NOT NULL,
    summary       TEXT,
    education     TEXT,
    experience    TEXT,
    skills        JSONB   NOT NULL DEFAULT '[]',
    is_primary    BOOLEAN NOT NULL DEFAULT FALSE,
    file_path     VARCHAR(255),
    file_name     VARCHAR(255),
    file_size     INTEGER,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE vacancies (
    id                SERIAL PRIMARY KEY,
    company_id        INTEGER NOT NULL REFERENCES company_profiles(id) ON DELETE CASCADE,
    title             VARCHAR(200) NOT NULL,
    description       TEXT NOT NULL,
    requirements      TEXT,
    responsibilities  TEXT,
    employment_type   VARCHAR(32) NOT NULL DEFAULT 'full_time',
    work_mode         VARCHAR(32) NOT NULL DEFAULT 'onsite',
    experience_level  VARCHAR(32) NOT NULL DEFAULT 'junior',
    salary_min        INTEGER,
    salary_max        INTEGER,
    currency          VARCHAR(10) NOT NULL DEFAULT 'UZS',
    country           VARCHAR(80),
    city              VARCHAR(80),
    skills            JSONB   NOT NULL DEFAULT '[]',
    deadline          DATE,
    is_active         BOOLEAN NOT NULL DEFAULT TRUE,
    views_count       INTEGER NOT NULL DEFAULT 0,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE applies (
    id            SERIAL PRIMARY KEY,
    vacancy_id    INTEGER NOT NULL REFERENCES vacancies(id) ON DELETE CASCADE,
    candidate_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    resume_id     INTEGER REFERENCES resumes(id) ON DELETE SET NULL,
    cover_letter  TEXT,
    status        VARCHAR(32) NOT NULL DEFAULT 'pending',
    hr_note       TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_apply_vacancy_candidate UNIQUE (vacancy_id, candidate_id)
);

CREATE TABLE favorites (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    vacancy_id  INTEGER NOT NULL REFERENCES vacancies(id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_favorite_user_vacancy UNIQUE (user_id, vacancy_id)
);

CREATE TABLE notifications (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       VARCHAR(200) NOT NULL,
    message     TEXT NOT NULL,
    type        VARCHAR(32) NOT NULL DEFAULT 'system',
    link        VARCHAR(255),
    is_read     BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## Muhim cheklovlar

| Cheklov | Jadval | Maqsad |
|---|---|---|
| `uq_apply_vacancy_candidate` | `applies` | Bir nomzod bir vakansiyaga faqat **1 marta** ariza topshiradi |
| `uq_favorite_user_vacancy` | `favorites` | Bir vakansiya sevimlilarga bir marta qo'shiladi |
| `user_id UNIQUE` | profillar | Bir foydalanuvchiga bitta profil |
| `ON DELETE CASCADE` | barcha bog'lanishlar | Foydalanuvchi o'chirilganda bog'liq yozuvlar ham o'chadi |
| `resume_id ON DELETE SET NULL` | `applies` | Resume o'chsa ham ariza tarixi saqlanadi |
