# LostRevenue

**Stop losing customers. Find the leaks. Fix the experience.**

LostRevenue is an evidence-based website conversion intelligence and revenue optimization platform. It inspects public websites for technical, UX, mobile, accessibility, messaging, and conversion barriers — without inventing fake revenue losses or requiring paid AI API keys.

## Quick Start (Docker)

```bash
cp .env.example .env
docker compose up -d --build
```

Access the application at `http://localhost:8080`.

Optional local AI (Ollama):
```bash
docker compose --profile ai up -d --build
```

## Local Development (Without Docker)

Backend:
```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

## Running Tests

```bash
# Backend (FastAPI, Auth, SSRF, Scoring, Revenue, Billing/Pesapal, Analytics)
cd backend && .venv/bin/pytest -v

# Frontend (Vitest + React Testing Library)
cd frontend && npm test
```

## Key Routes

- `/` — SaaS Landing Page with live Revenue Scenario Calculator and pricing
- `/register` & `/login` — Account registration and authentication
- `/audit/acme-cloud-demo` — Public shareable sample opportunity report (generated from a clearly labelled local demonstration website)
- `/dashboard` — Authenticated SaaS workspace (Overview, Audits, Revenue Leaks, Calculator, Competitors, Monitoring, Analytics, Experiment Lab, Reports, Workspaces, Billing, Settings)

## Documentation

- [Deployment Guide](docs/DEPLOYMENT.md)
- [Billing & Backend Payment Integration](docs/BILLING.md)
- [Security & SSRF Protection](docs/SECURITY.md)
- [Development Progress](DEVELOPMENT_PROGRESS.md)
