# Sabah Digital Force (SDF) — Full-Stack Digital Agency, Website Engine & Marketplace Platform

## 1. Project Overview
Sabah Digital Force (SDF) is a full-stack business application built for Sabah UMKM, local entrepreneurs, SMEs, and manufacturers. It integrates four core capabilities:
1. **Digital Marketing Services** (Product promotion, social media marketing, TikTok campaigns, content & branding, business digitalization)
2. **Website Services & Client Website Management Engine** (Manageable business websites, template gallery, domain/hosting tracking, live website preview)
3. **Learning & Consultation Services** (Configurable inquiry-based coaching and advisory bookings without pre-invented fixed pricing)
4. **Local Product Showcase & Marketplace** (Admin-moderated Sabah product catalog, shopping cart, checkout, order tracking, and Billplz payment integration)

## 2. Technology Stack & Architectural Rules
- **Frontend:** Pure HTML5, CSS3, and Vanilla JavaScript ES6+ (`frontend/`). Zero frontend frameworks (no React, Vue, Angular, Svelte, Next.js) and zero Node.js/npm build steps.
- **Backend:** Python FastAPI (`backend/app/`) with modular routers, Pydantic v2 schemas, SQLAlchemy 2.0 ORM, and Alembic migrations.
- **Database:** PostgreSQL 16 (with SQLite support for local development and standalone test execution).
- **Payment Gateway:** Billplz v3 API with HMAC-SHA256 `X-Signature` webhook verification and idempotency keys.
- **Zero-Dependency Local Runner:** `scripts/run_dev_server.py` (uses Python standard library `http.server` + `sqlite3` for instant local preview when PostgreSQL/pip packages are not yet installed).

## 3. Project Structure
```text
sdf-platform/
├── backend/
│   ├── alembic/                  # Database migration environment & 001_initial_schema.py
│   ├── app/
│   │   ├── api/v1/endpoints/     # auth, public, marketplace, payments, client, admin, uploads
│   │   ├── core/                 # config, database, security (PBKDF2 + HS256 JWT), deps, rate_limit
│   │   ├── models/               # 26 normalized SQLAlchemy models
│   │   ├── schemas/              # Pydantic request/response validation models
│   │   └── services/             # Billplz integration & idempotent database seeder
│   ├── uploads/                  # Validated image uploads
│   └── requirements.txt
├── frontend/
│   ├── index.html                # Public homepage (HTML-first, anti-blank-page compliant)
│   ├── pages/                    # 14 public, client, admin, and live site preview HTML pages
│   ├── assets/                   # Official SDF SVG logos & template/product graphics
│   ├── css/                      # 7 modular stylesheets (variables, reset, base, components, layouts, pages, responsive)
│   └── js/                       # ES6 modules (config, api, auth, components, navigation, validation, utils, modules/*)
├── scripts/
│   └── run_dev_server.py         # Zero-dependency local HTTP + SQLite server
├── tests/
│   └── test_platform.py          # Automated asset, auth, RBAC, client isolation & Billplz tests
├── nginx/nginx.conf              # Production reverse proxy configuration
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── README.md
├── SECURITY.md
├── TESTING.md
└── DEPLOYMENT.md
```

## 4. Local Installation & Setup (FastAPI + PostgreSQL)

### Step 1: Configure Environment
```bash
cp .env.example .env
# Edit .env with a strong SECRET_KEY, PostgreSQL DATABASE_URL, and Billplz Sandbox credentials
```

### Step 2: Create Virtual Environment & Install Backend Dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

### Step 3: PostgreSQL Database Setup
```sql
CREATE USER sdf_user WITH PASSWORD 'sdf_password';
CREATE DATABASE sdf_platform OWNER sdf_user;
GRANT ALL PRIVILEGES ON DATABASE sdf_platform TO sdf_user;
```

### Step 4: Run Alembic Database Migrations
```bash
cd backend
alembic upgrade head
```

### Step 5: Start the Full-Stack Application
```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
- **Public Website:** `http://localhost:8000/`
- **Interactive OpenAPI / Swagger Docs:** `http://localhost:8000/docs`

### Alternative: Instant Zero-Dependency Local Run (No pip/PostgreSQL Required)
```bash
python3 scripts/run_dev_server.py
```
Access `http://127.0.0.1:8000/` immediately.

## 5. Default Seeded Accounts (Change Passwords Immediately in Production)
- **Super Admin:** `admin@sabahdigitalforce.my` / `ChangeMe@SDF2026!`
- **Demo UMKM Client:** `demo.client@sabahdigitalforce.my` / `ClientDemo@2026!`

## 6. Billplz Sandbox Configuration
1. Register a sandbox account at `https://www.billplz-sandbox.com/`.
2. Create a Billing Collection and copy the **Collection ID**, **API Secret Key**, and **X-Signature Key**.
3. Set `BILLPLZ_SANDBOX=true`, `BILLPLZ_API_KEY`, `BILLPLZ_COLLECTION_ID`, and `BILLPLZ_X_SIGNATURE_KEY` in `.env`.
4. Ensure `PUBLIC_BASE_URL` is publicly reachable (e.g., via HTTPS reverse proxy or tunnel) when testing live sandbox webhooks at `/api/v1/payments/billplz/callback`.

## 7. Running Tests
```bash
python3 tests/test_platform.py
```

## 8. Troubleshooting
- **Blank page or CORS error when opening HTML via `file://`:** Always access the frontend over HTTP (`http://localhost:8000/` or `python3 -m http.server 8080` inside `frontend/`) because ES6 modules require HTTP/HTTPS origins.
- **Service order cannot initiate Billplz payment:** By design, official package prices are configurable (`is_price_configured = false`). An Admin must set the official quote amount in **Admin Dashboard → Packages & Pricing** before payment initiation.
