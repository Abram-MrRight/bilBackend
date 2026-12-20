# 🚀 BilSend Backend (Django REST API)
<p align="center"> <img src="media/readme/readmeHeader.png" width="800"/> </p>

# 📌 Overview

BilSend is a mobile-based remittance management system designed to digitize and simplify money transfer operations between clients and a remittance company.

It allows clients to:

Upload proof of payment
Receive transaction receipts
Communicate via WhatsApp integration

Admins can:

Verify and update transactions in real time
Manage users and analytics
Control remittance workflows

The backend is built using Django REST Framework and powers both the Flutter client app and admin applications.

# 🎯 Purpose

This system was built to:
Digitize money remittance workflows
Improve communication between clients and staff
Enable real-time transaction tracking
Provide centralized admin control
Reduce manual verification and paperwork

# 📱 System Components
Client App (Flutter) – Upload payments, view receipts, track status
Admin App (Flutter) – Manage and verify transactions
Super Admin Panel (Django) – Analytics, users, transactions
Backend API (Django REST Framework) – Core system engine

```
🏗 System Architecture
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│  Flutter Client │      │  Flutter Staff  │      │  Admin Web      │
│      App        │      │      App        │      │  Panel (Django) │
└────────┬────────┘      └────────┬────────┘      └────────┬────────┘
         │                        │                        │
         └────────────────────────┼────────────────────────┘
                                  │
                          ┌───────▼───────┐
                          │  Django REST  │
                          │    API        │
                          │  (bilSend)    │
                          └───────┬───────┘
                                  │
              ┌───────────────────┼───────────────────┐
              │                   │                   │
       ┌──────▼──────┐     ┌──────▼──────┐     ┌──────▼──────┐
       │ PostgreSQL  │     │    AWS S3   │     │ WhatsApp    │
       │  Database   │     │  (Files)    │     │  Business   │
       └─────────────┘     └─────────────┘     └─────────────┘
```
## ⚙️ Tech Stack
Backend: Django + Django REST Framework
Database: PostgreSQL / MySQL / SQLite
Auth: JWT / Token Authentication
Storage: Local / AWS S3
Messaging: WhatsApp Business API
Admin UI: Django Templates

# 📡 API Overview
```
🔐 Authentication
Endpoint	Method	Description
/auth/login/	POST	User login
/auth/register/	POST	Register user
/auth/logout/	GET	Logout
👤 Users
Endpoint	Method	Description
/users/	GET	List users
/users/{id}/	GET	Get user
/users/{id}/update/	PUT	Update user
/users/delete/	DELETE	Delete account
💰 Transactions
Endpoint	Method	Description
/transactions/	GET	List transactions
/transactions/{id}	GET	Transaction detail
/transactions/	POST	Create transaction
📎 Proofs
Endpoint	Method	Description
/proofs/	POST	Upload proof
/proof_list/	GET	View proofs
/proofs/{id}/status/	POST	Update status
```

## 🖼️ Screenshots

🧑‍💼 Login Page
<p align="center"> <img src="media/readme/login.png" width="700"/> </p>
💰 User Dashboard
<p align="center"> <img src="media/readme/users.png" width="700"/> </p>
📤 Uploaded Proof
<p align="center"> <img src="media/readme/proofs.png" width="700"/> </p>

# ⚙️ Setup & Installation
## 1️⃣ Clone Project
```
git clone https://github.com/Abram-MrRight/bilBackend.git
```

cd bilBackend
## 2️⃣ Create Virtual Environment
```
python -m venv venv
```
```
source venv/bin/activate   # Windows: venv\Scripts\activate
```
## 3️⃣ Install Dependencies
```
pip install -r requirements.txt
```

## 4️⃣ Environment Setup

Copy `.env.example` to `.env` and fill in real values (it documents every
setting the app reads — database, email, Cloudflare R2, Turnstile, Groq):
```
cp .env.example .env
```

## 5️⃣ Run Server
```
python manage.py migrate
python manage.py runserver
```
# 🚀 Deployment

## 🐳 Option A: Docker / Dokploy (recommended)

The backend is container-ready: `Dockerfile` + `docker-compose.yml` at the
repo root, `requirements/` split into `base.txt`/`dev.txt`/`prod.txt` (same
layout as the movieApp backend), so it can be pushed to
[Dokploy](https://dokploy.com).

Production runs its **own** Postgres (the `db` service in
`docker-compose.yml`) instead of the Neon database local dev's `.env`
points at — the server has the disk for it. Because of that second
service, deploy this as a **Docker Compose** application in Dokploy, not
a plain single-Dockerfile one.

**In Dokploy:**
1. Create an Application, point it at this repo/path (`Bil_backend/`), build type **Docker Compose** (uses `docker-compose.yml` as-is — `web` + `db`).
2. Add the environment variables from `.env` (production values — see below) in Dokploy's Environment tab, plus `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` for the new `db` service. Dokploy injects these itself; you do not need to commit a production `.env`.
3. Add **volume mounts** for `/app/local_certs` on `web` (the RSA keypair used by `api/utils.py` for field-in-transit encryption — upload `private_key.pem`/`public_key.pem` into it once, never bake real keys into the image) and let `postgres_data` on `db` persist normally (already declared in the compose file).
4. Set the exposed port to `8000` on `web` and let Dokploy's Traefik handle the domain + HTTPS (do **not** also run nginx/certbot in front of it — that's only needed for the manual VPS path below).
5. Deploy. `web` runs `migrate` → `collectstatic` → `gunicorn` on start (see `docker-compose.yml`'s `command`); `db` just needs to come up first, which `depends_on` already ensures.
6. Since this is a brand-new Postgres (nothing to migrate from Neon), the first deploy's `migrate` creates all tables fresh — no data import step needed.

**Production env values that differ from local dev's `.env`:**
```
DEBUG=False
DJANGO_SECRET_KEY=<50+ random chars — generate one, don't reuse the dev default>
ALLOWED_HOSTS=bil.atong-abraham.site
CSRF_TRUSTED_ORIGINS=https://bil.atong-abraham.site
CERTS_DIR=/app/local_certs
LOG_BASE_DIR=/app/logs
POSTGRES_DB=bilsend
POSTGRES_USER=bilsend
POSTGRES_PASSWORD=<a strong password — required, compose refuses to start without it>
```
`DATABASE_URL` is no longer taken from `.env` in production — compose
builds it itself from the `POSTGRES_*` vars above, pointed at the `db`
service (see the `web.environment` block in `docker-compose.yml`). Local
dev keeps using Neon via `.env`'s existing `DATABASE_URL`, unchanged. The
`CLOUDFLARE_R2_*`, `EMAIL_*`, `TURNSTILE_*` and `GROQ_*` keys still carry
over from local `.env` as-is. Media and static files are **not** volumed:
both already read/write straight to Cloudflare R2 in production
(`STORAGES` in `bil/settings.py`), so `web` only persists `local_certs`
and `db` only persists `postgres_data`.

**To test the image locally** (needs Docker Desktop running):
```
docker compose build
docker compose up
```

## 🖥️ Option B: Manual VPS (legacy)

## 1️⃣ Install Server Dependencies
```
sudo apt update && sudo apt upgrade -y
sudo apt install python3-pip python3-venv nginx git -y
```
## 2️⃣ Clone Project on Server
```
cd /var/www/projects
git clone https://github.com/Abram-MrRight/bilBackend.git
cd bilBackend
```
## 3️⃣ Create Virtual Environment
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
## 4️⃣ Configure Environment Variables
```
nano .env
```
Set production values:
```
DEBUG=False
ALLOWED_HOSTS=bil.atong-abraham.site,165.232.180.102

DATABASE_ENGINE=django.db.backends.postgresql
```
## 5️⃣ Run Migrations & Collect Static
```
python manage.py migrate
python manage.py collectstatic --noinput
```
## 6️⃣ Gunicorn Service
```
sudo systemctl restart gunicorn_bilBackend
sudo systemctl status gunicorn_bilBackend
```
## 7️⃣ Nginx Restart
```
sudo systemctl restart nginx
```
## 📂 Project Structure
```
bilSend/
│
├── apps/
│   ├── users/
│   ├── transactions/
│   ├── proofs/
│
├── core/
├── config/
├── docs/
│   └── images/
├── manage.py
└── requirements.txt
```
## 📞 Support
```
📱 WhatsApp: 0782494005
📧 Email: atongkurabraham@gmail.com
📄 License

```
MIT License — free to use and modify.
