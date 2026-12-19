## Project Architecture Profile (Layer 2)

- **Maturity:** `standard` <!-- poc | standard | critical -->
- **Stack:** `<frontend + backend + db>`
- **Primary Style:** `modular-monolith`

### Layer Map
`**/` matches any depth; delete the patterns this repo does not use. Rename `frontend/` / `backend/` if the repo uses other roots (`web/`, `server/`, `apps/*/`).

| Layer | Paths | Active Paradigm | Boundary / Contract |
|---|---|---|---|
| **UI Components** | `frontend/**/components/`, `frontend/**/ui/` | Atomic Design, Composition, SoC | Presentational only; no direct API/DB side effects |
| **Frontend Features** | `frontend/**/features/`, `frontend/**/pages/`, `frontend/**/screens/`, `frontend/**/app/` | SoC, Fail Fast on API responses | Consume typed contracts only |
| **Frontend Shared / Client** | `frontend/**/shared/`, `frontend/**/lib/`, `frontend/**/hooks/`, `frontend/**/api/`, `frontend/**/services/` | Pure helpers, Schema validation | Never imports from features or pages; validate API responses |
| **API Boundaries** | `backend/**/routes/`, `backend/**/routers/`, `backend/**/controllers/`, `backend/**/middlewares/`, `backend/**/validations/`, `backend/**/api/` | Fail Fast, Defensive validation, Idempotency | Strict input schemas; auth/RBAC enforced at boundary |
| **Backend Domain** | `backend/**/services/`, `backend/**/domain/`, `backend/**/use-cases/` | CQS, Pure logic, SOLID (on demand) | No HTTP/framework coupling |
| **Data / Infra** | `backend/**/models/`, `backend/**/repositories/`, `backend/**/db/`, `backend/**/database/`, `infra/` | ACID (core), BASE (cache/async), Twelve-Factor | Explicit transactions; env-driven config |

### Legacy Quarantine
- `none`

### Verification Commands
- **Backend:** `<command>`
- **Frontend:** `<command>`

### Quality Gates (measured by `eng-metrics`)
- **Hotfix max diff:** `50 lines, 3 files` <!-- critical: 30 lines, 2 files -->
- **Max file length:** `400` <!-- critical: 300 -->
- **Forbidden imports:** `frontend/ -> backend/; backend/ -> frontend/; frontend/**/shared/, frontend/**/lib/, frontend/**/hooks/ -> frontend/**/features/, frontend/**/pages/, frontend/**/screens/; backend/**/services/, backend/**/domain/, backend/**/use-cases/, backend/**/models/, backend/**/repositories/ -> backend/**/routes/, backend/**/routers/, backend/**/controllers/, backend/**/middlewares/; backend/**/models/, backend/**/repositories/ -> backend/**/services/, backend/**/domain/` <!-- "src, src -> target, target; ..."; `**/` matches any depth -->
- **Churn window:** `6 months`
- **Coverage:** `<optional; required for critical, e.g. pytest --cov --cov-fail-under=80>`
