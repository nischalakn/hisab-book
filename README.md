# Hisab Book — Personal Expense, Income & Savings Tracker

A full-stack personal finance, budgeting, and group expense-splitting web application (and installable Progressive Web App) built with **FastAPI**, **SQLAlchemy 2.x + Alembic**, **Supabase PostgreSQL**, and **React 19 + Material UI (MUI v7)**.

---

## Detailed Features

### 1. Authentication, Security & Profile Management
- **Plain Table-Based Auth**: Credentials are stored in an isolated `login` table using **bcrypt** password hashing and stateless **HS256 JWT** tokens (no Supabase Auth dependency).
- **Password Visibility Toggle**: Sign In, Register, and Change Password forms include an eye-icon toggle to inspect typed passwords.
- **Integrated Profile Page (`/profile`)**:
  - Clickable bottom-left user profile card in the sidebar with live **Avatar** preview.
  - Upload and auto-resize a custom profile picture (128×128 JPEG), or remove it to fall back to user initials.
  - Update **username** (with uniqueness validation), **display name**, **email**, **timezone**, and **default currency**, or **change password** securely.

### 2. Income Tracking & Real-Time Wallet Balance
- **Income Ledger (`/income`)**: Record credits such as **Salary**, **Friend Transfer**, **Freelance**, **Investment**, **Refund**, **Gift**, or any custom source, complete with date, description, and `#tags`.
- **Wallet Balance**: Automatically computed across all time (`Total Income − Total Expenses`), alongside monthly net cashflow and monthly savings rate %.

### 3. Expense Tracking, Custom Categories & Tags
- **Expense Ledger (`/expenses`)**: Add, edit, delete, paginate, and filter expenses by **month**, **category**, or date range.
- **Custom Categories**: Create custom categories with a custom name and hex badge color directly from the Expenses page (`+ Custom Category`), alongside 7 seeded defaults (`Food`, `Transport`, `Entertainment`, `Bills`, `Shopping`, `Health`, `Other`).
- **Free-Form `#Tags`**: Attach multiple `#tags` (e.g. `#groceries`, `#subscriptions`, `#commute`) to expenses, income entries, and shared group expenses to surface spending patterns in Reports.

### 4. Income-Capped Monthly Budgets & Custom Alert Rules
- **Per-Month Budgets (`/budgets`)**: Set spending limits per category for any `YYYY-MM` month.
- **Wallet / Income Cap Enforcement**: Total allocated budgets for a month cannot exceed your available **income / wallet balance pool** (`422` validation with clear remaining-pool indicators).
- **Copy Previous Month**: One-click copy of category budgets from the previous month into the selected month (respecting the available pool).
- **Threshold Alert Rules (`/alerts`)**: Default rules trigger an amber warning at **90%** (`Only 10% left`) and a red alert at **100%** (`Budget exceeded`). Add custom rules globally or per category, toggle active/inactive, and view live alert banners on the Dashboard.

### 5. Savings Goals & Contributions
- **Goal Tracking (`/savings`)**: Create savings goals with target amount and optional target date.
- **Contributions**: Record deposits toward any goal and monitor real-time completion progress bars (`progress_percent`).

### 6. Group Expense Sharing & Debt Simplification
- **Group Management (`/groups`)**: Create shared groups (e.g., trips, roommates) and view member rosters.
- **Instagram-Style Member Search**: Search users live by **display name or `@username`** (`GET /auth/users/search`) and add them to a group.
- **Flexible Splitting**: Split shared bills by **Equal**, **Exact Amounts**, or **Percentages (%)** (with automatic rounding remainder handling and `#tags`).
- **Simplified Balances & Settlements**: Greedy debt-simplification algorithm computes minimum transfers (`who owes whom`) and updates balances immediately when a **Settle Up** payment is recorded.

### 7. Comprehensive Reports & Bank E-Statements
- **Analytics Dashboard (`/reports`)**:
  - **KPI Cards**: Wallet Balance, Monthly Savings Rate %, Monthly Net Cashflow, and **Financial Runway** (months your current wallet balance can sustain based on average monthly spend).
  - **Monthly Cashflow Chart**: Recharts composed bar + line chart comparing monthly Income, Expense, and Net Cashflow across the year.
  - **Category Breakdown Donut**: Interactive pie/donut chart showing spending distribution by category.
  - **Budget vs Spend Chart**: Grouped bar chart comparing budgeted limits against actual spending.
  - **Top Spending Tags Table**: Aggregates total spend and transaction count per `#tag` to spot recurring leaks.
- **Bank E-Statement Exports**: Select any custom date range (`From` → `To`) and download:
  - **CSV Statement** (`hisab-statement-<start>-to-<end>.csv`)
  - **PDF Bank E-Statement** (`hisab-statement-<start>-to-<end>.pdf`) with Account Holder details, Opening Balance, Credits, Debits, Running Balance per transaction, and Closing Balance.

### 8. Pure Material UI, Dark Mode, Currency Switcher & PWA
- **Pure Material UI (MUI v7)**: Clean, high-contrast cards, tables, and dialogs.
- **Dark / Light Mode Toggle**: Switch themes anytime from the top-right AppBar (persisted in `localStorage`).
- **Instant Currency Switcher**: Click the currency chip (`INR`, `USD`, `EUR`, `GBP`) in the top-right AppBar to switch formatting and persist the preference.
- **Responsive Desktop & Mobile/Android PWA**: Compact layout on desktop browsers, thumb-friendly bottom navigation on mobile/Android, and installable as a standalone Chrome / Android app (`manifest.webmanifest` + Workbox service worker).

---

## Architecture

```mermaid
flowchart LR
    UI["React 19 + MUI v7 PWA\n(Vite + Recharts)"]
    API["FastAPI Backend\n(Router -> Service -> Repo)"]
    DB["Supabase PostgreSQL 17\n(14 Normalized Tables)"]

    UI -->|"REST JSON + Bearer JWT"| API
    API -->|"SQLAlchemy 2.x + psycopg3"| DB
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite 6, Material UI (MUI v7), Recharts, Axios, React Router v7, `vite-plugin-pwa`, ESLint |
| **Backend** | Python 3.14, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, `psycopg[binary]`, `bcrypt`, `PyJWT`, `fpdf2` |
| **Database** | Supabase-hosted PostgreSQL 17 ([docs/DATABASE.md](docs/DATABASE.md)) |
| **Containers** | Single root `Dockerfile`, `docker-compose.yml` |

---

## Environment Setup

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Fill in your Supabase and JWT values in `.env`:
   - `DATABASE_URL` — Supabase **Session/Transaction Pooler** URI (URL-encode special characters in the password, e.g. `@` → `%40`).
   - `SUPABASE_URL` & `VITE_SUPABASE_URL` — Supabase Project URL.
   - `SUPABASE_SERVICE_ROLE_KEY` — Supabase `service_role` key (backend only).
   - `VITE_SUPABASE_ANON_KEY` — Supabase `anon` key.
   - `JWT_SECRET` — Random secret (`openssl rand -hex 32`).
   - `JWT_EXPIRE_MINUTES=60`, `CORS_ORIGINS=http://localhost:5173`, `VITE_API_BASE_URL=http://localhost:8000`.

---

## Running Locally (Without Docker)

**Backend:**
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev   # http://localhost:5173
```

---

## Running With Containers

### Option 1: Single Root `Dockerfile` (All-in-One Container)
Builds the React PWA and serves both the FastAPI backend (`/api/*`) and frontend SPA (`/`) from a single container:

```bash
# Docker
docker build -t hisab-book .
docker run -d --name hisab-book --env-file .env -p 8000:8000 hisab-book

# Podman (Fedora Silverblue / Arch Distrobox)
distrobox-host-exec podman build -t hisab-book .
distrobox-host-exec podman run -d --name hisab-book --env-file .env -p 127.0.0.1:8000:8000 -p "[::1]:8000:8000" hisab-book
```
Open `http://localhost:8000`.

### Option 2: Two-Container `docker-compose.yml`
```bash
docker compose up --build
```
Or with Podman on Fedora Silverblue:
```bash
distrobox-host-exec podman build -t hisab-book-backend ./backend
distrobox-host-exec podman build -t hisab-book-frontend --build-arg VITE_API_BASE_URL=http://localhost:8000 ./frontend
distrobox-host-exec podman run -d --name hisab-book-backend --env-file .env -p 127.0.0.1:8000:8000 -p "[::1]:8000:8000" localhost/hisab-book-backend:latest
distrobox-host-exec podman run -d --name hisab-book-frontend -p 127.0.0.1:5173:80 -p "[::1]:5173:80" localhost/hisab-book-frontend:latest
```

---

## Deploying to Render

1. Push the repository to GitHub/GitLab (`.env` is excluded by `.gitignore`).
2. In Render Dashboard, click **New + → Web Service** and connect your repository.
3. Set **Language/Runtime** to `Docker` (uses the root `Dockerfile`), and set **Health Check Path** to `/api/health`.
4. Add environment variables in Render (`DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `JWT_SECRET`, `JWT_EXPIRE_MINUTES=60`, `CORS_ORIGINS=https://<your-service>.onrender.com`).
5. Deploy — both the React PWA and FastAPI API will be served from your Render HTTPS URL.

---

## Testing

**Backend (`pytest`):**
```bash
cd backend
../.venv/bin/pytest -v
```

**Frontend (`eslint` + TypeScript + Vite build):**
```bash
cd frontend
npm run lint
npm run build
```

---

## Project Structure

```
hisab-book/
├── backend/                 # FastAPI backend (see backend/README.md for full file guide)
│   ├── alembic/             # Database migrations (0001 - 0003)
│   ├── app/                 # Routers, services, repositories, models, schemas, security
│   ├── tests/               # Pytest suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── public/              # PWA icons (192x192, 512x512, apple-touch-icon)
│   ├── src/                 # Pure MUI React app (pages, contexts, API client)
│   ├── Dockerfile
│   └── nginx.conf
├── db/                      # schema.sql & seed.sql
├── docs/DATABASE.md         # ER diagram & column reference
├── Dockerfile               # Single all-in-one container (Frontend + Backend)
├── docker-compose.yml       # Two-service compose file
├── .env.example
└── README.md
```
