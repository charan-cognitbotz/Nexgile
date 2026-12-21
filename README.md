# NEXGILE – FactoryIQ Manufacturing Excellence Portal

Enterprise manufacturing management portal built with **React + Vite + Tailwind CSS**, **Python FastAPI**, and **SQLite + SQLAlchemy + Alembic**.

## Modules Implemented
1. **Authentication & RBAC:** JWT + bcrypt, 12 customer/internal/admin roles, project & site access control, password reset token workflow.
2. **Executive & Role-Based Dashboards:** 8 KPI cards, 6 Recharts visualizations, 6 searchable/sortable tables, quick actions, and persona views.
3. **Program & Project Tracking:** Portfolio KPIs, project CRUD, archiving, interactive Gantt-style milestone timeline, work orders, BOM & ECO.
4. **Production Visibility:** Shop-floor dashboard, production line status & capacity utilization, shift output, inline inspection Pareto, CSV export.
5. **Quality & Compliance:** Quality issues, NCR workflow, CAPA (5-Why, Fishbone, 8D), SPC control charts & Cp/Cpk calculations, certifications, audits, calibrations.
6. **Supply Chain & Materials:** Purchase orders, supplier scorecards, warehouse inventory & stock movements, logistics shipments, forecast collaboration.
7. **After-Sales Service:** RMA intake, repair cases, warranty claims, spare parts catalogue, EOL notices.
8. **Collaboration & Documents:** Multipart document upload/download, version control, approval workflow, bulk ZIP packaging, project discussions, Knowledge Base.
9. **Analytics & Reporting:** Executive & program analytics, rule-based operational risk indicators, saved report views, CSV & PDF exports.
10. **Integrations, Notifications & Global Search:** Mock adapters for ERP, MES, PLM, QMS, WMS; notification bell & triggers; permission-aware global search.

## Local Development Setup

### 1. Backend (FastAPI + SQLite)
```powershell
cd backend
copy .env.example .env
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API docs: `http://127.0.0.1:8000/docs`

### 2. Frontend (React + Vite)
```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```
App URL: `http://localhost:5173`

## Production Build & Deployment
- **Frontend Build:** `cd frontend && npm run build` (outputs static assets to `frontend/dist/`).
- **Backend Startup:** `cd backend && .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000`
- **Environment Variables:** Configure `SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS`, and `UPLOAD_DIR` in `backend/.env` (never commit real secrets).
- **SQLite Backup:** Back up `backend/factoryiq.db` and `backend/uploads/` on a regular schedule (e.g., `sqlite3 factoryiq.db ".backup factoryiq_backup.db"`).

## Testing
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
