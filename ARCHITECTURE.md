# NEXGILE – FactoryIQ Manufacturing Excellence Portal
## Architecture, Database Schema, API Plan & Folder Structure

> **Note:** The two FactoryIQ Functional Requirements images were not attached in the initial prompt. This architecture is derived from the complete specification provided in the prompt and can be refined if additional visual requirements are shared.

---

## 1. High-Level System Architecture

```
+-------------------------------------------------------------------+
|                     Frontend (React + Vite)                       |
|  Tailwind CSS | React Router | Axios | Lucide React | Recharts    |
|  - Protected Routes & RBAC UI Guards                              |
|  - Light / Dark Theme (Navy, White, Light Grey Enterprise Palette)|
|  - 12 Application Modules + Global Search + Notifications         |
+---------------------------------+---------------------------------+
                                  | REST API (JSON / Multipart / CSV / PDF)
                                  | JWT Bearer Auth
+---------------------------------v---------------------------------+
|                    Backend (Python FastAPI)                       |
|  Uvicorn | Pydantic v2 | SQLAlchemy 2.0 ORM | Alembic | bcrypt    |
|  - Auth & RBAC + Project-Level Authorization Dependencies         |
|  - Modular Routers & Service Layer                                |
|  - Integration Adapters (Mock/Sample: ERP, MES, PLM, QMS, WMS)    |
+---------------------------------+---------------------------------+
                                  |
+---------------------------------v---------------------------------+
|                  Database & File Storage                          |
|  - SQLite (backend/factoryiq.db) with FK constraints & indexes    |
|  - Local Document & Evidence Storage (backend/uploads/)           |
+-------------------------------------------------------------------+
```

---

## 2. Folder Structure

### Backend (`backend/`)
```
backend/
  app/
    main.py                 # FastAPI app, CORS, lifespan, router registration
    config.py               # Pydantic Settings loaded from .env
    database.py             # SQLAlchemy engine, SessionLocal, Base, SQLite FK pragma
    models/                 # SQLAlchemy ORM models (34+ tables + association tables)
      __init__.py
      auth.py               # User, Role, Permission, role_permissions, UserProjectAccess
      program.py            # CustomerAccount, Site, Program, Project, Milestone, WorkOrder
      production.py         # ProductionLine, ProductionRecord
      quality.py            # QualityIssue, NCR, CAPA, Audit, Certification
      supply_chain.py       # Supplier, PurchaseOrder, Inventory, Shipment, Forecast, BOM, ECO
      after_sales.py        # RMA, RepairCase, WarrantyClaim, SparePart, EOLNotice
      collaboration.py      # Document, DocumentVersion, Comment, Notification, ActivityLog, Report
    schemas/                # Pydantic v2 request/response schemas
    routers/                # FastAPI APIRouter per module
      auth.py
      users.py
      projects.py
      production.py
      quality.py
      supply_chain.py
      after_sales.py
      documents.py
      analytics.py
      notifications.py
      search.py
      integrations.py
    services/               # Business logic & integration adapters (ERP, MES, PLM, QMS, WMS)
    dependencies/           # Auth (get_current_user), RBAC, project-level access checks
    middleware/             # Request logging / error handling middleware
    utils/                  # Security (bcrypt, JWT), pagination, file helpers, seed helpers
  migrations/               # Alembic migrations (env.py, versions/)
  tests/                    # Pytest test suite
  uploads/                  # Uploaded documents & evidence files
  alembic.ini
  requirements.txt
  .env.example
```

### Frontend (`frontend/`)
```
frontend/
  src/
    assets/
    components/             # Reusable UI (DataTable, KpiCard, Modal, StatusBadge, ThemeToggle, etc.)
    layouts/                # MainLayout (Sidebar + Topbar), AuthLayout
    pages/                  # Login, Register, Unauthorized, NotFound, Profile, Settings
    modules/
      dashboard/            # Executive & Customer Dashboards
      projects/             # Programs, Projects, Milestones, Gantt, Work Orders, NPI Gates
      production/           # Production Lines, WIP, Output vs Plan, Yield, Rework, Shifts
      quality/              # NCR, CAPA (5-Why, Fishbone, 8D), SPC (Cp/Cpk), Audits, Certifications
      supply-chain/         # POs, Suppliers, Inventory, Shipments, Forecasts, BOM, ECO, EOL
      after-sales/          # RMA, Repair Cases, Warranty Claims, Spare Parts, EOL Support
      collaboration/        # Documents, Versions, Approvals, Knowledge Base, Comments, Bulk Packages
      analytics/            # Analytics, Reports, Exports (PDF/CSV), Integrations, User Admin
    services/               # Axios instance + per-module API clients
    hooks/                  # Custom hooks (useAuth, useTheme, useDebounce, etc.)
    context/                # AuthContext, ThemeContext, NotificationContext
    routes/                 # ProtectedRoute, RoleRoute, AppRoutes
    utils/                  # Formatters, constants, role helpers
    App.jsx
    main.jsx
  index.html
  package.json
  vite.config.js
```

---

## 3. Database Schema (SQLite + SQLAlchemy ORM)

### Auth & RBAC
- `roles`: `id`, `name` (unique), `category` (`customer` | `internal`), `description`, `created_at`
- `permissions`: `id`, `code` (unique, e.g. `projects:read`), `module`, `description`
- `role_permissions`: `role_id` (FK), `permission_id` (FK), composite PK
- `users`: `id`, `email` (unique, indexed), `full_name`, `hashed_password`, `role_id` (FK), `customer_account_id` (FK nullable), `user_type` (`customer` | `internal`), `department`, `is_active`, `created_at`, `updated_at`
- `user_project_access`: `id`, `user_id` (FK), `project_id` (FK), `access_level` (`viewer` | `contributor` | `manager`), unique(`user_id`, `project_id`)

### Core Accounts, Programs & Projects
- `customer_accounts`: `id`, `name` (unique), `code` (unique), `industry`, `tier`, `account_manager_id` (FK users), `status`, `created_at`
- `sites`: `id`, `name`, `code` (unique), `country`, `city`, `timezone`, `site_type`, `is_active`
- `programs`: `id`, `code` (unique), `name`, `customer_account_id` (FK), `owner_id` (FK users), `status`, `health_status` (`green` | `amber` | `red`), `start_date`, `target_end_date`, `description`, `created_at`
- `projects`: `id`, `code` (unique), `name`, `program_id` (FK), `site_id` (FK), `manager_id` (FK users), `npi_stage` (`concept` | `evt` | `dvt` | `pvt` | `mp`), `status`, `health_status`, `progress_pct`, `start_date`, `target_date`, `created_at`
- `milestones`: `id`, `project_id` (FK), `title`, `stage_gate`, `due_date`, `completed_date`, `status`, `owner_id` (FK users), `sort_order`
- `work_orders`: `id`, `wo_number` (unique), `project_id` (FK), `site_id` (FK), `production_line_id` (FK nullable), `part_number`, `quantity_planned`, `quantity_completed`, `status`, `priority`, `scheduled_start`, `scheduled_end`, `created_at`

### Production Visibility
- `production_lines`: `id`, `code` (unique), `name`, `site_id` (FK), `capacity_per_hour`, `status`, `is_active`
- `production_records`: `id`, `work_order_id` (FK), `production_line_id` (FK), `record_date`, `shift` (`A` | `B` | `C`), `planned_qty`, `actual_qty`, `wip_qty`, `good_qty`, `rework_qty`, `scrap_qty`, `yield_pct`, `oee_pct`, `is_sample_data`, `created_at`

### Quality & Compliance
- `quality_issues`: `id`, `issue_code` (unique), `project_id` (FK), `site_id` (FK), `title`, `severity` (`low` | `medium` | `high` | `critical`), `status`, `reported_by_id` (FK users), `detected_at`, `created_at`
- `ncrs`: `id`, `ncr_number` (unique), `quality_issue_id` (FK nullable), `project_id` (FK), `work_order_id` (FK nullable), `defect_type`, `disposition` (`rework` | `scrap` | `use_as_is` | `return_to_vendor`), `status`, `root_cause_summary`, `owner_id` (FK users), `created_at`
- `capas`: `id`, `capa_number` (unique), `ncr_id` (FK nullable), `project_id` (FK), `title`, `methodology` (`5_why` | `fishbone` | `8d`), `analysis_data` (JSON), `corrective_action`, `preventive_action`, `status`, `due_date`, `owner_id` (FK users), `created_at`
- `audits`: `id`, `audit_code` (unique), `title`, `audit_type` (`internal` | `customer` | `iso` | `supplier`), `site_id` (FK), `project_id` (FK nullable), `auditor_name`, `scheduled_date`, `completed_date`, `score`, `findings_count`, `status`, `created_at`
- `certifications`: `id`, `cert_number` (unique), `name`, `standard` (e.g. `ISO 9001`, `IATF 16949`, `ISO 13485`), `site_id` (FK), `issuing_body`, `issue_date`, `expiry_date`, `status`, `created_at`

### Supply Chain & Materials
- `suppliers`: `id`, `code` (unique), `name`, `category`, `country`, `on_time_delivery_pct`, `quality_rating_pct`, `risk_level`, `status`, `created_at`
- `purchase_orders`: `id`, `po_number` (unique), `supplier_id` (FK), `project_id` (FK nullable), `order_date`, `expected_delivery_date`, `total_amount`, `currency`, `status`, `created_at`
- `inventory`: `id`, `part_number` (unique per site), `part_name`, `site_id` (FK), `supplier_id` (FK nullable), `quantity_on_hand`, `safety_stock`, `reorder_point`, `unit_of_measure`, `unit_cost`, `updated_at`
- `shipments`: `id`, `tracking_number` (unique), `purchase_order_id` (FK nullable), `project_id` (FK nullable), `carrier`, `origin`, `destination`, `shipped_date`, `eta_date`, `delivered_date`, `status`, `created_at`
- `forecasts`: `id`, `project_id` (FK), `part_number`, `period_month`, `customer_forecast_qty`, `committed_qty`, `actual_qty`, `deviation_pct`, `status`, `updated_at`
- `boms`: `id`, `bom_code` (unique), `project_id` (FK), `part_number`, `revision`, `parent_part_number`, `component_part_number`, `component_name`, `quantity_per`, `unit_of_measure`, `status`, `created_at`
- `ecos`: `id`, `eco_number` (unique), `project_id` (FK), `title`, `description`, `reason`, `impact_level`, `status`, `requested_by_id` (FK users), `approved_by_id` (FK users nullable), `effective_date`, `created_at`

### After-Sales Service
- `rmas`: `id`, `rma_number` (unique), `customer_account_id` (FK), `project_id` (FK nullable), `part_number`, `serial_number`, `failure_reason`, `quantity`, `status`, `received_date`, `created_at`
- `repair_cases`: `id`, `case_number` (unique), `rma_id` (FK), `technician_id` (FK users nullable), `diagnosis`, `repair_action`, `status`, `turnaround_days`, `completed_date`, `created_at`
- `warranty_claims`: `id`, `claim_number` (unique), `rma_id` (FK nullable), `customer_account_id` (FK), `part_number`, `claim_amount`, `warranty_status` (`pending` | `approved` | `rejected` | `settled`), `submitted_date`, `created_at`
- `spare_parts`: `id`, `part_number` (unique), `name`, `compatible_projects`, `stock_qty`, `min_stock_qty`, `lead_time_days`, `unit_price`, `status`, `updated_at`
- `eol_notices`: `id`, `notice_number` (unique), `part_number`, `project_id` (FK nullable), `title`, `announcement_date`, `last_time_buy_date`, `end_of_support_date`, `replacement_part`, `status`, `created_at`

### Collaboration, Knowledge, Notifications & Analytics
- `documents`: `id`, `doc_number` (unique), `title`, `category` (`engineering` | `quality` | `evidence` | `knowledge_base` | `compliance`), `project_id` (FK nullable), `current_version`, `approval_status` (`draft` | `in_review` | `approved` | `rejected`), `uploaded_by_id` (FK users), `created_at`, `updated_at`
- `document_versions`: `id`, `document_id` (FK), `version_number`, `file_name`, `file_path`, `file_size`, `mime_type`, `checksum`, `change_notes`, `uploaded_by_id` (FK users), `created_at`
- `comments`: `id`, `entity_type`, `entity_id`, `author_id` (FK users), `parent_id` (FK comments nullable), `body`, `created_at`
- `notifications`: `id`, `user_id` (FK), `title`, `message`, `category`, `severity`, `entity_type`, `entity_id`, `is_read`, `created_at`
- `activity_logs`: `id`, `user_id` (FK nullable), `action`, `entity_type`, `entity_id`, `details` (JSON), `ip_address`, `created_at`
- `reports`: `id`, `name`, `report_type`, `filters` (JSON), `created_by_id` (FK users), `is_shared`, `last_run_at`, `created_at`

---

## 4. API Endpoint Plan (`/api/v1/...`)

- **Auth (`/api/v1/auth`)**: `POST /login`, `POST /register`, `GET /me`, `POST /refresh`, `POST /change-password`
- **Users & Roles (`/api/v1/users`)**: `GET /`, `POST /`, `GET /{id}`, `PATCH /{id}`, `GET /roles`, `GET /permissions`, `POST /{id}/project-access`
- **Projects & Programs (`/api/v1/projects`)**:
  - `GET/POST /programs`, `GET/PATCH /programs/{id}`
  - `GET/POST /projects`, `GET/PATCH /projects/{id}`, `GET /projects/{id}/gantt`
  - `GET/POST /milestones`, `PATCH /milestones/{id}`
  - `GET/POST /work-orders`, `PATCH /work-orders/{id}`
  - `GET /sites`, `GET /customer-accounts`
- **Production (`/api/v1/production`)**:
  - `GET /dashboard`, `GET/POST /lines`, `GET/POST /records`, `GET /shift-performance`, `GET /capacity`
- **Quality (`/api/v1/quality`)**:
  - `GET/POST /issues`, `GET/POST /ncrs`, `PATCH /ncrs/{id}`
  - `GET/POST /capas`, `PATCH /capas/{id}`
  - `GET/POST /audits`, `GET/POST /certifications`
  - `GET /spc` (Cp/Cpk metrics)
- **Supply Chain (`/api/v1/supply-chain`)**:
  - `GET/POST /suppliers`, `GET/POST /purchase-orders`, `PATCH /purchase-orders/{id}`
  - `GET/POST /inventory`, `PATCH /inventory/{id}`
  - `GET/POST /shipments`, `GET/POST /forecasts`
  - `GET/POST /boms`, `GET/POST /ecos`, `PATCH /ecos/{id}`
- **After-Sales (`/api/v1/after-sales`)**:
  - `GET/POST /rmas`, `PATCH /rmas/{id}`, `GET/POST /repairs`, `PATCH /repairs/{id}`
  - `GET/POST /warranty-claims`, `GET/POST /spare-parts`, `GET/POST /eol-notices`
- **Documents & Collaboration (`/api/v1/documents`)**:
  - `GET /`, `POST /upload`, `GET /{id}/download`, `POST /{id}/versions`, `PATCH /{id}/approval`
  - `POST /bulk-package` (ZIP export), `GET/POST /comments`
- **Analytics & Reports (`/api/v1/analytics`)**:
  - `GET /executive`, `GET /customer`, `GET /risk-alerts`
  - `GET/POST /reports`, `GET /reports/{id}/export?format=csv|pdf`
- **Notifications (`/api/v1/notifications`)**:
  - `GET /`, `PATCH /{id}/read`, `POST /read-all`
- **Global Search (`/api/v1/search`)**:
  - `GET /?q=...` (searches projects, work orders, NCRs, POs, documents, RMAs, spare parts)
- **Integrations (`/api/v1/integrations`)**:
  - `GET /status` (ERP, MES, PLM, QMS, WMS mock adapters clearly labeled as sample/simulated)
