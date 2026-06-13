# 🧠 Smart Job Portal — Backend API

A scalable Django REST Framework backend for a job portal with JWT authentication,
role-based access, smart job recommendations, and async email notifications.

---

## 🏗️ Project Structure

```
smart_job_portal/
├── manage.py
├── requirements.txt
├── .env.example                   ← copy to .env and fill in values
├── setup_db.sql                   ← MySQL setup script
│
├── smart_job_portal/              ← Django project package
│   ├── settings.py
│   ├── urls.py                    ← root URL config
│   ├── celery.py                  ← Celery app
│   └── wsgi.py
│
└── apps/
    ├── users/                     ← Auth, profiles, skills
    │   ├── models.py              ← User, CandidateProfile, RecruiterProfile, Skill
    │   ├── serializers.py
    │   ├── views.py
    │   ├── urls.py
    │   ├── permissions.py         ← IsCandidate, IsRecruiter, IsOwnerOrAdmin
    │   └── admin.py
    │
    ├── jobs/                      ← Job postings
    │   ├── models.py              ← Job, JobSkill
    │   ├── serializers.py
    │   ├── views.py
    │   ├── urls.py
    │   ├── filters.py             ← JobFilter (location, salary, skill, type)
    │   └── admin.py
    │
    ├── applications/              ← Apply, track, status pipeline
    │   ├── models.py              ← Application, ApplicationNote
    │   ├── serializers.py
    │   ├── views.py
    │   ├── urls.py
    │   └── admin.py
    │
    ├── recommendations/           ← Smart scoring engine
    │   ├── engine.py              ← RecommendationEngine (scoring algorithm)
    │   ├── views.py
    │   └── urls.py
    │
    └── notifications/
        └── tasks.py               ← Celery email tasks
```

---

## 🗄️ Database Schema

```
users               ←──── candidate_profiles ────────→ skills
  │                              │                         ↑
  │ (recruiter)                  └── candidate_skills ─────┘
  │
  ↓
recruiter_profiles

jobs  ←─── job_skills ────→ skills
  │
  ↓
applications ←─── application_notes
```

### Entity Relationships
| Table               | Key Relationships                                        |
|---------------------|----------------------------------------------------------|
| `users`             | AUTH_USER_MODEL; 1-to-1 with candidate/recruiter profile |
| `candidate_profiles`| FK → users; M2M → skills via `candidate_skills`         |
| `recruiter_profiles`| FK → users                                               |
| `skills`            | Shared tag table (M2M with candidates and jobs)          |
| `jobs`              | FK → users(recruiter); M2M → skills via `job_skills`     |
| `applications`      | FK → users(candidate) + jobs; unique(candidate, job)     |
| `application_notes` | FK → applications + users(recruiter)                     |

---

## ⚡ Quick Start

### 1. Clone & Virtual Environment
```bash
git clone https://github.com/your-repo/smart-job-portal.git
cd smart_job_portal
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. MySQL Setup
```bash
mysql -u root -p < setup_db.sql
```

### 3. Environment Variables
```bash
cp .env.example .env
# Edit .env with your DB credentials, email settings, secret key
```

### 4. Django Setup
```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### 5. Start Celery (async email notifications)
```bash
# In a separate terminal:
celery -A smart_job_portal worker -l info

# Optional: Beat scheduler for periodic tasks
celery -A smart_job_portal beat -l info
```

---

## 🔐 Authentication Flow

```
POST /api/v1/auth/register/    → creates user + profile
POST /api/v1/auth/login/       → returns { access, refresh, user }
Authorization: Bearer <access_token>   (add to all subsequent requests)
POST /api/v1/auth/token/refresh/       → get new access token
POST /api/v1/auth/logout/      → blacklists refresh token
```

---

## 📖 Complete API Reference

### Auth & Users  (`/api/v1/auth/`)
| Method | Endpoint              | Role      | Description                        |
|--------|-----------------------|-----------|------------------------------------|
| POST   | `register/`           | Public    | Register candidate or recruiter    |
| POST   | `login/`              | Public    | Obtain JWT tokens                  |
| POST   | `logout/`             | Any       | Blacklist refresh token            |
| POST   | `token/refresh/`      | Any       | Refresh access token               |
| GET    | `me/`                 | Any       | Current user + profile             |
| PUT    | `me/`                 | Any       | Update name                        |
| POST   | `change-password/`    | Any       | Change password                    |
| GET    | `profile/candidate/`  | Candidate | View candidate profile             |
| PUT    | `profile/candidate/`  | Candidate | Update profile + skills            |
| GET    | `profile/recruiter/`  | Recruiter | View recruiter/company profile     |
| PUT    | `profile/recruiter/`  | Recruiter | Update company profile             |
| POST   | `upload-resume/`      | Candidate | Upload resume (PDF/DOC, max 5MB)   |
| GET    | `skills/`             | Any       | List all skill tags                |
| POST   | `skills/`             | Any       | Create new skill tag               |

### Jobs  (`/api/v1/jobs/`)
| Method | Endpoint              | Role        | Description                        |
|--------|-----------------------|-------------|------------------------------------|
| GET    | `/`                   | Any         | List active jobs (filter + search) |
| POST   | `/`                   | Recruiter   | Create a job posting               |
| GET    | `my-postings/`        | Recruiter   | List own jobs (all statuses)       |
| GET    | `<id>/`               | Any         | Job detail (+ increments views)    |
| PUT    | `<id>/`               | Recruiter   | Update job (owner only)            |
| PATCH  | `<id>/`               | Recruiter   | Partial update                     |
| DELETE | `<id>/`               | Recruiter   | Delete job (owner only)            |
| PATCH  | `<id>/status/`        | Recruiter   | Change status quickly              |

**Job Filter Query Params:**
```
?search=python                       full-text search (title, description)
?location=bangalore                  partial match
?job_type=full_time&job_type=remote  multi-select
?experience_level=junior
?salary_min=600000&salary_max=1500000
?is_remote=true
?skill=3                             filter by skill ID
?ordering=-created_at,salary_min
```

### Applications  (`/api/v1/applications/`)
| Method | Endpoint              | Role        | Description                        |
|--------|-----------------------|-------------|------------------------------------|
| GET    | `/`                   | Candidate   | My application history             |
| POST   | `/`                   | Candidate   | Apply for a job                    |
| GET    | `<id>/`               | Candidate   | Application detail                 |
| POST   | `<id>/withdraw/`      | Candidate   | Withdraw application               |
| GET    | `job/<job_id>/`       | Recruiter   | All applications for a job         |
| PATCH  | `<id>/status/`        | Recruiter   | Update status + add note           |
| GET    | `<id>/recruiter-view/`| Recruiter   | Full detail with notes             |

**Application Status Pipeline:**
```
Applied → Shortlisted → Interview → Offered
                    ↘           ↘
                    Rejected    Rejected
Candidate: any active → Withdrawn
```

### Recommendations  (`/api/v1/recommendations/`)
| Method | Endpoint              | Role      | Description                        |
|--------|-----------------------|-----------|------------------------------------|
| GET    | `/`                   | Candidate | Top recommended jobs               |
| GET    | `<job_id>/score/`     | Candidate | Match score breakdown for a job    |

**Recommendation Query Params:**
```
?limit=10            max results (default 10, max 50)
?include_applied=1   include already-applied jobs
```

---

## 📊 Recommendation Engine Algorithm

```
Score = 0.50 × skill_score
      + 0.25 × experience_score
      + 0.15 × location_score
      + 0.10 × salary_score

Skill Score:
  - For each required job skill:
    - mandatory skill weight = 2×, optional = 1×
    - candidate's proficiency vs required proficiency → ratio (0.0–1.0)
  - score = Σ earned / Σ total

Experience Score: exact=1.0, ±1 level=0.7, ±2=0.4, >2=0.1

Location Score: remote job=1.0, exact match=1.0, preferred=0.8, no match=0.2

Salary Score: full overlap=1.0, partial overlap=proportional, job < expectation=0.2
```

---

## 🧪 Sample API Calls

### Register a Candidate
```bash
curl -X POST http://localhost:8000/api/v1/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "alice@example.com",
    "first_name": "Alice",
    "last_name": "Smith",
    "role": "candidate",
    "password": "SecurePass123",
    "confirm_password": "SecurePass123"
  }'
```

### Login
```bash
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "alice@example.com", "password": "SecurePass123"}'
```

### Create a Job (Recruiter)
```bash
curl -X POST http://localhost:8000/api/v1/jobs/ \
  -H "Authorization: Bearer <recruiter_access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Senior Python Developer",
    "description": "We need a Python expert...",
    "job_type": "full_time",
    "experience_level": "senior",
    "status": "active",
    "location": "Bangalore",
    "is_remote": true,
    "salary_min": 1200000,
    "salary_max": 2000000,
    "vacancies": 2,
    "skills_input": [
      {"skill_id": 1, "proficiency": "advanced", "is_mandatory": true},
      {"skill_id": 2, "proficiency": "intermediate", "is_mandatory": false}
    ]
  }'
```

### Get Job Recommendations
```bash
curl http://localhost:8000/api/v1/recommendations/?limit=5 \
  -H "Authorization: Bearer <candidate_access_token>"
```

---

## 🔧 Tech Stack

| Component       | Technology                               |
|-----------------|------------------------------------------|
| Framework       | Django 4.2 + DRF 3.14                   |
| Auth            | JWT (djangorestframework-simplejwt)      |
| Database        | MySQL 8.x                               |
| Task Queue      | Celery + Redis                          |
| Filtering       | django-filter                           |
| API Docs        | drf-spectacular (Swagger + Redoc)        |
| File Storage    | Django default (local) / AWS S3 (prod)  |

---

## 📄 API Documentation (Swagger)
Once running, visit:
- Swagger UI: http://localhost:8000/api/docs/swagger/
- Redoc:      http://localhost:8000/api/docs/redoc/
- OpenAPI:    http://localhost:8000/api/schema/
