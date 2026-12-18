# LostRevenue Deployment Guide

## Production Architecture

LostRevenue deploys as a Docker Compose modular monolith:
- **nginx**: Reverse proxy on port 80/443 with security headers and gzip compression
- **frontend**: Next.js standalone production server
- **backend**: FastAPI API server (SQLAlchemy 2 + PostgreSQL)
- **worker** & **scheduler**: Celery background workers and beat scheduler (Redis broker)
- **browser-worker**: Network-isolated Playwright rendering container
- **postgres** & **redis**: Persistent named volumes on internal network only (never exposed publicly)
- **ollama** (optional `--profile ai`): Local open-source LLM inference

## 1. Environment Variables & Secrets

Copy `.env.example` to `.env` on the host and replace all secrets:

```bash
cp .env.example .env
openssl rand -hex 32  # Use for SECRET_KEY and BROWSER_WORKER_TOKEN
```

Required production variables:
- `SECRET_KEY` — 64-char random hex string for JWT signing
- `POSTGRES_PASSWORD` — strong database password
- `APP_URL`, `API_URL`, `CORS_ORIGINS` — your production domain (e.g. `https://app.yourdomain.com`)
- `PAYMENT_PROVIDER` — `pesapal` for live/sandbox gateway, or `local` for development mode
- `PESAPAL_ENV` — `sandbox` or `live`
- `PESAPAL_CONSUMER_KEY` & `PESAPAL_CONSUMER_SECRET` — backend-only gateway credentials (never exposed to frontend)
- `PESAPAL_CALLBACK_URL` — `https://app.yourdomain.com/dashboard/billing?checkout=complete`
- `PESAPAL_IPN_URL` — `https://app.yourdomain.com/api/v1/billing/webhooks/provider`

## 2. One-Command Host Deployment

```bash
./infrastructure/scripts/deploy.sh
```

The script validates required secrets, checks Compose syntax, builds and launches all containers, and polls `/health` until ready.

## 3. Automated CI/CD (GitHub Actions)

`.github/workflows/ci.yml` runs backend `pytest`, frontend `vitest` + `next build`, and `docker compose config` on every push and PR.

To enable automatic SSH deploy on pushes to `main`, configure these GitHub repository variables/secrets:
- Variable `DEPLOY_HOST`: Your server IP or hostname
- Variable `DEPLOY_USER`: SSH username
- Variable `DEPLOY_PATH`: Repo path on server (default `/opt/lostrevenue`)
- Secret `DEPLOY_SSH_KEY`: Private SSH key for deployment

## 4. Database Backups

```bash
./infrastructure/scripts/backup.sh
```
