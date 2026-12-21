# NEXGILE – FactoryIQ Development Status

Last Updated: 2026-12-21

## Phase Progress

| Phase | Description | Status | Notes |
|---|---|---|---|
| Phase 1 | Project setup and architecture | Complete | Architecture, schema, API plan in `ARCHITECTURE.md` |
| Phase 2 | FastAPI backend and SQLite database setup | Complete | 44 SQLAlchemy tables, Alembic migrations applied (`factoryiq.db`) |
| Phase 3 | Authentication and user management | Complete | JWT + bcrypt, 12 RBAC roles, user CRUD, project/site access |
| Phase 4 | React application shell and dashboard | Complete | AppShell, global search, notifications, 8 KPIs, 6 charts, 6 tables |
| Phase 5 | Program and project tracking | Complete | Portfolio, projects CRUD/archive, Gantt milestones, work orders, BOM/ECO |
| Phase 6 | Production visibility | Complete | Production dashboard, lines, capacity, shift output, inspections, CSV export |
| Phase 7 | Quality and compliance | Complete | Quality issues, NCR, CAPA (5-Why/Fishbone/8D), SPC (Cp/Cpk), certs, audits, calibration |
| Phase 8 | Supply chain | Complete | Suppliers, POs, inventory & stock movements, shipments, forecasts |
| Phase 9 | After-sales service | Complete | Service dashboard, RMAs, repairs, warranty claims, spare parts, EOL notices |
| Phase 10 | Collaboration and documents | Complete | Upload/download, versioning, approvals, bulk ZIP, comments, Knowledge Base |
| Phase 11 | Analytics and reporting | Complete | Executive analytics, rule-based risk indicators, saved reports, CSV & PDF exports |
| Phase 12 | Integrations, notifications and testing | Complete | Mock adapters (ERP/MES/PLM/QMS/WMS), notification triggers, global search, 18 pytest tests |

## Verification Summary
- **Alembic Head:** `9a0f0d25d779` (applied cleanly to `backend/factoryiq.db`).
- **Backend Pytest (`pytest -v`):** **18/18 passed** (`test_health_and_db.py`, `test_phase3_4.py`, `test_phase5_12.py`).
- **Frontend Production Build (`npm run build`):** Succeeded.

## Pending Manual Configuration
- **SMTP Server:** Not configured; password reset generates a secure hashed token in SQLite (with a dev preview token when `DEBUG=true`).
- **External Integrations (ERP/MES/PLM/QMS/WMS):** Running in clearly labeled simulated/mock adapter mode until live credentials/endpoints are configured.
- **Gerber / CAD File Viewers:** Not bundled; unsupported binary formats are downloadable rather than rendered inline.
