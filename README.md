# JOBIFY — Ish Topish Platformasi (Backend)

**Jobify** — ish beruvchilar (HR / Company) va ish qidiruvchilar (Candidate) ni bog'lovchi
platformaning backend tizimi. Kompaniyalar vakansiya joylaydi, nomzodlar resume yaratib
vakansiyalarga ariza topshiradi, HR arizalarni ko'rib chiqadi, admin esa platformani boshqaradi.

FastAPI + PostgreSQL + JWT + Celery + Redis + Docker asosida qurilgan.

---

## Mundarija

- [Texnologiyalar](#texnologiyalar)
- [Imkoniyatlar](#imkoniyatlar)
- [Loyiha tuzilishi](#loyiha-tuzilishi)
- [Tez ishga tushirish (Docker)](#tez-ishga-tushirish-docker)
- [Lokal ishga tushirish](#lokal-ishga-tushirish-dockersiz)
- [Muhit o'zgaruvchilari](#muhit-ozgaruvchilari-env)
- [Demo akkauntlar](#demo-akkauntlar)
- [API endpointlar](#api-endpointlar)
- [Rollar va ruxsatlar](#rollar-va-ruxsatlar-matritsasi)
- [Qidiruv va filtrlash](#qidiruv-filtr-va-sahifalash)
- [Validatsiyalar](#validatsiyalar)
- [Xavfsizlik](#xavfsizlik)
- [Ma'lumotlar bazasi](#malumotlar-bazasi)
- [Celery, Redis va email](#celery-redis-va-email)
- [Testlar](#testlar)
- [Postman](#postman)
- [Deployment](#deployment)

---

## Texnologiyalar

| Qatlam | Texnologiya |
|---|---|
| Framework | FastAPI 0.115 (Pydantic v2) |
| ORM | SQLAlchemy 2.0 (async, `Mapped` / `mapped_column`) |
| Ma'lumotlar bazasi | PostgreSQL 16 + asyncpg |
| Migratsiya | Alembic (async) |
| Autentifikatsiya | JWT (PyJWT) — access + refresh, DB da saqlanadigan refresh token |
| Parol | bcrypt |
| Fon vazifalar | Celery + Redis |
| Cache | Redis |
| Konteynerlash | Docker + docker compose |
| Testlar | pytest + pytest-asyncio + httpx |
| Hujjat | Swagger (`/docs`), ReDoc (`/redoc`) |

## Imkoniyatlar

- **Auth** — register, login, refresh (rotatsiya bilan), logout, change password, me
- **Profile** — nomzod va kompaniya profillari, avatar/logo yuklash, ochiq kompaniya sahifasi
- **Resume** — to'liq CRUD, PDF yuklash (5 MB gacha), yuklab olish, asosiy resume belgilash
- **Vacancy** — to'liq CRUD, qidiruv, 10+ filtr, saralash, sahifalash, ko'rishlar hisobi
- **Apply** — ariza topshirish, HR tomonidan holat o'zgartirish, bekor qilish
- **Favorite** — sevimli vakansiyalar
- **Notification** — ariza va holat o'zgarishlari bo'yicha bildirishnomalar + email
- **Admin panel** — statistika, foydalanuvchilar, bloklash, rol berish, kompaniya tasdiqlash

## Loyiha tuzilishi

```
8_oyimtihon/
├── app/
│   ├── main.py                  # FastAPI ilovasi, CORS, static, exception handlerlar
│   ├── worker.py                # Celery ilovasi va tasklar
│   ├── core/
│   │   ├── config.py            # Settings (.env)
│   │   ├── security.py          # bcrypt + JWT
│   │   └── exceptions.py        # AppError iyerarxiyasi va handlerlar
│   ├── db/
│   │   ├── base.py              # DeclarativeBase + TimestampMixin
│   │   └── session.py           # async engine, get_db
│   ├── models/                  # user, profile, resume, vacancy, apply, favorite,
│   │                            # notification, enums, types
│   ├── schemas/                 # Pydantic v2 (Create / Update / Out, PageOut, filters)
│   ├── api/
│   │   ├── deps.py              # get_current_user, require_roles, pagination
│   │   └── v1/                  # auth, profile, resume, vacancy, apply,
│   │                            # favorite, notification, admin, router
│   └── services/                # auth, vacancy, apply, notification, storage, cache
├── alembic/                     # migratsiyalar
├── scripts/seed.py              # demo ma'lumotlar
├── tests/                       # 50 ta test
├── media/                       # yuklangan fayllar (resumes, avatars, logos)
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── postman_collection.json
└── DRAWSQL.md                   # ERD + DDL
```

## Tez ishga tushirish (Docker)

```bash
git clone <repo-url>
cd 8_oyimtihon

cp .env.example .env
# .env ichida SECRET_KEY ni o'zgartiring: openssl rand -hex 32

docker compose up --build -d

# Demo ma'lumotlarni yuklash (ixtiyoriy)
docker compose exec web python -m scripts.seed
```

Migratsiyalar `web` konteyneri ishga tushganda avtomatik qo'llanadi.

> 8000-port band bo'lsa `.env` ichidagi `WEB_PORT` ni o'zgartiring (`DB_PORT`, `REDIS_PORT` ham shunday).

| Manzil | Tavsif |
|---|---|
| http://localhost:8000/docs | Swagger UI |
| http://localhost:8000/redoc | ReDoc |
| http://localhost:8000/health/ | Healthcheck |

Loglar va to'xtatish:

```bash
docker compose logs -f web
docker compose logs -f worker
docker compose down          # ma'lumotlar saqlanadi
docker compose down -v       # baza ham o'chadi
```

## Lokal ishga tushirish (Dockersiz)

Talab: Python 3.12+ va ishlayotgan PostgreSQL.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # POSTGRES_* qiymatlarini o'zingiznikiga moslang

alembic upgrade head
python -m scripts.seed             # ixtiyoriy

uvicorn app.main:app --reload
```

Celery worker (Redis kerak):

```bash
celery -A app.worker.celery_app worker --loglevel=info
```

> Redis ishlamayotgan bo'lsa ilova baribir ishlaydi — cache o'chadi, email esa
> `EMAILS_ENABLED=False` bo'lganda logga yoziladi.

## Muhit o'zgaruvchilari (.env)

| O'zgaruvchi | Default | Tavsif |
|---|---|---|
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | `jobify` | PostgreSQL ulanishi |
| `POSTGRES_HOST` | `localhost` | Docker'da — `db` |
| `POSTGRES_PORT` | `5432` | |
| `DATABASE_URL` | — | To'liq DSN; berilsa yuqoridagilar e'tiborsiz qoldiriladi |
| `SECRET_KEY` | — | JWT imzo kaliti. **Ishlab chiqarishda albatta o'zgartiring** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token muddati |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token muddati |
| `CORS_ORIGINS` | `*` | Vergul bilan ajratilgan ro'yxat |
| `MAX_UPLOAD_SIZE` | `5242880` | 5 MB |
| `REDIS_URL` | `redis://localhost:6379/0` | Cache va Celery broker |
| `CACHE_TTL` | `60` | Vakansiya ro'yxati cache muddati (sekund) |
| `EMAILS_ENABLED` | `False` | `True` bo'lsa bildirishnomalar Celery navbatiga qo'yiladi va SMTP orqali yuboriladi |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` | — | SMTP sozlamalari |
| `WEB_PORT` / `DB_PORT` / `REDIS_PORT` | `8000` / `5433` / `6379` | Docker host portlari — band bo'lsa o'zgartiring |

## Demo akkauntlar

`python -m scripts.seed` dan keyin (barcha parollar — `Parol123`):

| Rol | Email |
|---|---|
| admin | `admin@jobify.uz` |
| hr | `hr@jobify.uz` (Jobify Tech) |
| hr | `hr2@jobify.uz` (Silk Road Solutions) |
| candidate | `candidate@jobify.uz` |
| candidate | `candidate2@jobify.uz` |

Swagger'da tokendan foydalanish: `POST /api/auth/login/` → javobdagi `access_token` ni
nusxalang → o'ng yuqoridagi **Authorize** tugmasini bosib qo'ying.

## API endpointlar

### Auth — `/api/auth`

| Metod | Endpoint | Ruxsat | Tavsif |
|---|---|---|---|
| POST | `/register/` | ochiq | Ro'yxatdan o'tish (`candidate` yoki `hr`), profil avtomatik yaratiladi |
| POST | `/login/` | ochiq | Access + refresh token |
| POST | `/refresh/` | ochiq | Token yangilash (eski refresh bekor qilinadi) |
| POST | `/logout/` | auth | Refresh tokenni bekor qilish |
| POST | `/change-password/` | auth | Parol almashtirish, barcha sessiyalar yopiladi |
| GET | `/me/` | auth | Joriy foydalanuvchi |

### Profile — `/api/profile`

| Metod | Endpoint | Ruxsat | Tavsif |
|---|---|---|---|
| GET | `/` | auth | Rolga mos profil |
| PUT | `/update/` | auth | Profilni yangilash (faqat rolga tegishli maydonlar) |
| POST | `/upload-image/` | auth | Avatar (candidate) yoki logo (HR) |
| GET | `/companies/{id}/` | ochiq | Kompaniya sahifasi |

### Resume — `/api/resumes`

| Metod | Endpoint | Ruxsat | Tavsif |
|---|---|---|---|
| GET | `/` | candidate | Mening resume'larim |
| POST | `/` | candidate | Resume yaratish |
| GET | `/{id}/` | egasi / HR* / admin | Ko'rish |
| PUT | `/{id}/` | egasi | Yangilash |
| DELETE | `/{id}/` | egasi | O'chirish (fayl ham o'chadi) |
| POST | `/{id}/upload/` | egasi | PDF yuklash (≤ 5 MB) |
| GET | `/{id}/download/` | egasi / HR* / admin | PDF yuklab olish |

\* HR faqat o'z vakansiyasiga shu resume bilan ariza kelgan bo'lsa ko'ra oladi.

### Vacancy — `/api/vacancies`

| Metod | Endpoint | Ruxsat | Tavsif |
|---|---|---|---|
| GET | `/` | ochiq | Ro'yxat: qidiruv + filtr + saralash + sahifalash |
| POST | `/create/` | hr | Vakansiya joylash |
| GET | `/my/` | hr | O'z vakansiyalari |
| GET | `/{id}/` | ochiq | Tafsilotlar (`views_count` oshadi) |
| PUT | `/{id}/` | egasi / admin | Yangilash |
| DELETE | `/{id}/` | egasi / admin | Soft delete (`is_active=false`) |
| GET | `/{id}/applies/` | egasi / admin | Kelgan arizalar |

### Apply — `/api/apply`

| Metod | Endpoint | Ruxsat | Tavsif |
|---|---|---|---|
| POST | `/{vacancy_id}/` | candidate | Ariza topshirish |
| GET | `/my/` | auth | Arizalarim (HR uchun — kompaniyaga kelganlari) |
| GET | `/{id}/` | egasi / HR / admin | Tafsilotlar |
| PATCH | `/{id}/status/` | vakansiya egasi | Holatni o'zgartirish |
| DELETE | `/{id}/` | egasi | Bekor qilish (faqat `pending`) |

### Favorite — `/api/favorites`

| Metod | Endpoint | Tavsif |
|---|---|---|
| GET | `/` | Sevimlilar ro'yxati |
| POST | `/{vacancy_id}/` | Qo'shish |
| DELETE | `/{vacancy_id}/` | Olib tashlash |

### Notification — `/api/notifications`

| Metod | Endpoint | Tavsif |
|---|---|---|
| GET | `/` | Ro'yxat (`?is_read=false` filtri bilan) |
| GET | `/unread-count/` | O'qilmaganlar soni |
| PATCH | `/{id}/read/` | O'qilgan deb belgilash |
| PATCH | `/read-all/` | Barchasini o'qilgan deb belgilash |

### Admin — `/api/admin` (faqat `admin`)

| Metod | Endpoint | Tavsif |
|---|---|---|
| GET | `/stats/` | Platforma statistikasi |
| GET | `/users/` | Foydalanuvchilar (qidiruv, rol, blok filtri) |
| PATCH | `/users/{id}/block/` | Bloklash / blokdan chiqarish |
| PATCH | `/users/{id}/role/` | Rolni o'zgartirish |
| DELETE | `/users/{id}/` | O'chirish |
| GET | `/vacancies/` | Barcha vakansiyalar (nofaollari ham) |
| PATCH | `/vacancies/{id}/toggle/` | Yoqish / o'chirish |
| PATCH | `/companies/{id}/verify/` | Kompaniyani tasdiqlash |

## Rollar va ruxsatlar matritsasi

| Amal | Candidate | HR | Admin |
|---|:---:|:---:|:---:|
| Vakansiyalarni ko'rish | ✅ | ✅ | ✅ |
| Vakansiya yaratish/tahrirlash | ❌ | ✅ (o'ziniki) | ✅ |
| Resume CRUD | ✅ | ❌ | ✅ |
| Ariza topshirish | ✅ | ❌ | — |
| Ariza holatini o'zgartirish | ❌ | ✅ (o'z vakansiyasi) | ✅ |
| Nomzod resume'sini ko'rish | o'ziniki | ariza kelganda | ✅ |
| Sevimlilar | ✅ | ✅ | ✅ |
| Admin panel | ❌ | ❌ | ✅ |

Ruxsatlar `app/api/deps.py` dagi qayta ishlatiladigan dependency'lar orqali beriladi:
`get_current_user`, `require_roles(*roles)`, `CurrentCandidate`, `CurrentHR`, `CurrentAdmin`.
Obyekt darajasidagi egalik tekshiruvi service qatlamida
(`vacancy_service.ensure_can_manage`, `apply_service.ensure_can_view`, ...).

## Qidiruv, filtr va sahifalash

`GET /api/vacancies/` quyidagi query parametrlarni qabul qiladi:

| Parametr | Misol | Tavsif |
|---|---|---|
| `search` | `python` | Sarlavha, tavsif va kompaniya nomi bo'yicha (`ILIKE`) |
| `country`, `city` | `Tashkent` | Joylashuv |
| `employment_type` | `full_time` | `full_time` / `part_time` / `contract` / `internship` |
| `work_mode` | `remote` | `remote` / `onsite` / `hybrid` |
| `experience_level` | `middle` | `intern` / `junior` / `middle` / `senior` / `lead` |
| `salary_min`, `salary_max` | `5000000` | Maosh oralig'i bo'yicha kesishma |
| `skills` | `?skills=python&skills=sql` | Barcha ko'rsatilgan ko'nikmalar mavjud bo'lishi kerak |
| `company_id` | `1` | Kompaniya bo'yicha |
| `ordering` | `-salary_max` | `-created_at`, `created_at`, `-salary_max`, `salary_max`, `-views_count`, `title` |
| `page`, `page_size` | `1`, `10` | `page_size` maksimum 100 |

Misol:

```bash
curl "http://localhost:8000/api/vacancies/?search=python&city=Tashkent&work_mode=remote&salary_min=8000000&skills=fastapi&ordering=-salary_max&page=1&page_size=10"
```

Javob formati barcha ro'yxatlar uchun bir xil:

```json
{
  "items": [ ... ],
  "total": 42,
  "page": 1,
  "page_size": 10,
  "pages": 5
}
```

Token bilan so'ralganda har bir vakansiyada `is_applied` va `is_favorite` belgilari ham keladi.

## Validatsiyalar

| Qoida | Javob |
|---|---|
| Bir nomzod bir vakansiyaga faqat 1 marta ariza topshiradi | `409 Conflict` |
| Deadline o'tgan vakansiyaga ariza topshirib bo'lmaydi | `400 Bad Request` |
| Yopilgan (`is_active=false`) vakansiyaga ariza | `400` |
| Resume yo'q holda ariza topshirish | `400` |
| Boshqa nomzodning resume'sini ishlatish | `403 Forbidden` |
| Faqat PDF: kengaytma + `content_type` + `%PDF` magic bytes | `400` |
| Fayl hajmi 5 MB dan katta | `413 Payload Too Large` |
| `salary_min > salary_max` | `422` |
| O'tmishdagi deadline | `422` |
| Parol < 8 belgi yoki harf+raqam yo'q | `422` |
| `admin` rolida o'zini ro'yxatdan o'tkazish | `422` |
| Arizani bekor qilish — faqat `pending` holatda | `400` |

Barcha xatoliklar bir xil formatda qaytadi:

```json
{ "detail": "Siz bu vakansiyaga allaqachon ariza topshirgansiz" }
```

Validatsiya xatolari qo'shimcha `errors` massivini ham o'z ichiga oladi.

## Xavfsizlik

- **Parol** — bcrypt bilan hashlanadi; javoblarda hech qachon qaytmaydi.
- **JWT** — access (30 daq) va refresh (7 kun); token ichida `sub`, `role`, `type`, `jti`.
- **Refresh rotatsiyasi** — har yangilanishda eski token DB da `revoked=true` bo'ladi,
  shuning uchun logout haqiqatdan ishlaydi va o'g'irlangan token qayta ishlatilmaydi.
- **Rollar** — `require_roles()` dependency; obyekt egaligi service qatlamida.
- **Fayllar** — nomi UUID ga almashtiriladi (path traversal oldini olish), turi va hajmi
  bo'laklab o'qish davomida tekshiriladi (butun fayl xotiraga olinmaydi).
- **Bloklangan foydalanuvchi** — har bir so'rovda `is_blocked` / `is_active` tekshiriladi.
- **CORS** — `.env` orqali boshqariladi.

## Ma'lumotlar bazasi

9 ta jadval: `users`, `refresh_tokens`, `candidate_profiles`, `company_profiles`,
`resumes`, `vacancies`, `applies`, `favorites`, `notifications`.

To'liq ERD va DrawSQL uchun tayyor DDL — [`DRAWSQL.md`](./DRAWSQL.md).

```mermaid
erDiagram
    USERS ||--o| CANDIDATE_PROFILES : ""
    USERS ||--o| COMPANY_PROFILES : ""
    USERS ||--o{ RESUMES : ""
    USERS ||--o{ APPLIES : ""
    USERS ||--o{ FAVORITES : ""
    USERS ||--o{ NOTIFICATIONS : ""
    USERS ||--o{ REFRESH_TOKENS : ""
    COMPANY_PROFILES ||--o{ VACANCIES : ""
    VACANCIES ||--o{ APPLIES : ""
    VACANCIES ||--o{ FAVORITES : ""
    RESUMES ||--o{ APPLIES : ""
```

Migratsiyalar:

```bash
alembic revision --autogenerate -m "izoh"
alembic upgrade head
alembic downgrade -1
```

## Celery, Redis va email

Bildirishnoma quyidagi hodisalarda yaratiladi va (yoqilgan bo'lsa) email jo'natiladi:

1. Ro'yxatdan o'tish → xush kelibsiz xati
2. Nomzod ariza topshirdi → HR ga xabar
3. HR ariza holatini o'zgartirdi → nomzodga xabar

```bash
celery -A app.worker.celery_app worker --loglevel=info
```

Redis, shuningdek, anonim foydalanuvchilar uchun vakansiya ro'yxatini cache'laydi
(TTL — `CACHE_TTL`, vakansiya yaratilganda/o'zgartirilganda avtomatik tozalanadi).

> Redis yoki SMTP mavjud bo'lmasa ilova xatosiz ishlashda davom etadi — bu qism
> `try/except` bilan himoyalangan (graceful degradation).

## Testlar

```bash
pytest -q
```

50 ta test — auth oqimi, resume CRUD va fayl validatsiyasi, vacancy CRUD/filtrlar,
apply tizimi qoidalari, rollar va admin panel. Testlar izolyatsiyalangan SQLite
bazasida ishlaydi, PostgreSQL talab qilinmaydi.

```
tests/test_auth.py          register, login, refresh rotatsiyasi, parol almashtirish
tests/test_resume.py        CRUD, PDF/hajm validatsiyasi, HR ko'rish huquqi
tests/test_vacancy.py       CRUD, 12 ta filtr holati, permission
tests/test_apply.py         takroriy ariza, deadline, resume egaligi, status oqimi
tests/test_permissions.py   rollar, profil maydonlari, admin panel, favorites
```

## Postman

`postman_collection.json` — 9 ta papka, 48 ta so'rov. Import qilgach:

1. `base_url` o'zgaruvchisi `http://localhost:8000` ga sozlangan.
2. **Auth → Login** so'rovini yuboring — `access_token` va `refresh_token` avtomatik
   collection o'zgaruvchilariga saqlanadi va qolgan so'rovlarga qo'llanadi.
3. Create so'rovlari `vacancy_id`, `resume_id`, `apply_id` ni ham avtomatik saqlaydi.

## Deployment

`docker-compose.yml` to'rt xizmatdan iborat: `db` (PostgreSQL 16), `redis`,
`web` (migratsiya + uvicorn), `worker` (Celery).

Ishlab chiqarishga chiqarishdan oldin:

1. `SECRET_KEY` ni yangilang — `openssl rand -hex 32`
2. `DEBUG=False`, `CORS_ORIGINS` ni aniq domenlarga cheklang
3. `DATABASE_URL` ni boshqariladigan PostgreSQL ga yo'naltiring
4. `web` oldiga Nginx/Caddy qo'yib HTTPS ni yoqing
5. `media/` uchun doimiy volume yoki S3 ga o'tishni ko'rib chiqing

---

## Video uchun ko'rsatish rejasi

1. Loyiha tuzilishi va `README.md` (30 s)
2. `docker compose up` → `/docs` ochilishi (1 daq)
3. Register (HR va candidate) → Login → Authorize (1 daq)
4. HR: kompaniya profilini to'ldirish → vakansiya yaratish (1 daq)
5. Candidate: resume yaratish → PDF yuklash → 6 MB fayl bilan xatoni ko'rsatish (1,5 daq)
6. Qidiruv va filtrlar: `search`, `city`, `work_mode`, `skills`, `page` (1 daq)
7. Apply → takroriy apply `409` → deadline xatosi (1,5 daq)
8. HR: arizalar ro'yxati → statusni `interview` ga o'zgartirish → candidate'da
   bildirishnoma (1 daq)
9. Admin: statistika, foydalanuvchini bloklash (1 daq)
10. `pytest -q` natijasi (30 s)
