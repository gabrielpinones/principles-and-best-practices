## Project Architecture Profile (Layer 2)

- **Maturity:** `standard` <!-- poc | standard | critical -->
- **Stack:** `<language / framework / runtime>`
- **Primary Style:** `<functional-core | oop-domain | modular-monolith | scripts>`

### Layer Map (Path-Scoped Rules)
Apply paradigm rules strictly within their declared paths. `**/` matches any depth; delete the patterns this repo does not use.

| Layer | Paths | Active Paradigm | Boundary / Contract |
|---|---|---|---|
| **Entry / API** | `**/routes/`, `**/routers/`, `**/controllers/`, `**/handlers/`, `**/api/` | Fail Fast, Defensive validation, Idempotency | Validate all external inputs with schema; never trust payloads |
| **Domain / Core** | `**/domain/`, `**/services/`, `**/core/`, `**/use-cases/` | Pure logic, Immutability, CQS, SOLID (on demand) | No direct HTTP, CLI, or DB client imports |
| **UI** | `**/components/`, `**/ui/` | Atomic Design, Composition, SoC | No business rules or direct DB/API persistence logic |
| **Data / Infra** | `**/models/`, `**/repositories/`, `**/db/`, `**/database/`, `**/infra/` | ACID (transactional) / BASE (cache, search) | Explicit transactions on multi-step writes; Twelve-Factor env config |

### Legacy Quarantine (Read-Only Outside `refactor` and Approved `hotfix`)
- `none` <!-- Replace with legacy paths, e.g. `src/legacy/`, `app/OldBilling/` -->
- New features touching quarantined modules must use an adapter/strangler boundary.

### Verification Commands (Pre-Flight / Post-Edit)
- **Test:** `<e.g., pytest / npm test / php artisan test>`
- **Typecheck / Lint:** `<e.g., tsc --noEmit / ruff check>`
- **Contract / E2E (if critical):** `<optional>`

### Quality Gates (measured by `eng-metrics`)
- **Hotfix max diff:** `50 lines, 3 files` <!-- critical: 30 lines, 2 files -->
- **Max file length:** `400` <!-- critical: 300 -->
- **Forbidden imports:** `**/domain/, **/services/, **/core/, **/use-cases/ -> **/routes/, **/routers/, **/controllers/, **/handlers/; **/components/, **/ui/ -> **/db/, **/database/, **/repositories/` <!-- "src, src -> target, target; ..."; `**/` matches any depth -->
- **Churn window:** `6 months`
- **Coverage:** `<optional; required for critical, e.g. pytest --cov --cov-fail-under=80>`
