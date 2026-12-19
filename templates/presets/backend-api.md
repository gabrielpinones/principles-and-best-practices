## Project Architecture Profile (Layer 2)

- **Maturity:** `standard` <!-- poc | standard | critical -->
- **Stack:** `<e.g., Laravel/PHP, FastAPI/Python, Express/Node, Axum/Rust, Go>`
- **Primary Style:** `modular-monolith`

### Layer Map
`**/` matches any depth; delete the patterns this repo does not use.

| Layer | Paths | Active Paradigm | Boundary / Contract |
|---|---|---|---|
| **HTTP / Controllers** | `**/routes/`, `**/routers/`, `**/controllers/`, `**/handlers/`, `**/middlewares/`, `**/middleware/`, `**/validations/`, `**/schemas/`, `app/Http/` | Fail Fast, Defensive validation | Validate requests at entry; thin controllers, no domain logic |
| **Domain / Actions** | `**/services/`, `**/domain/`, `**/use-cases/`, `app/Actions/` | CQS (Commands vs Queries), Pure logic, SOLID (on demand) | Explicit DTOs/types; idempotency keys on mutating writes; no `req`/`res` objects |
| **Persistence** | `**/models/`, `**/repositories/`, `**/db/`, `**/database/`, `**/migrations/`, `app/Models/` | ACID for core writes; BASE for cache/queues | Transactions for multi-table writes; no raw user input in queries |
| **Config / Jobs** | `**/config/`, `**/jobs/`, `**/workers/`, `**/queues/` | Twelve-Factor, Idempotency | All secrets/config via env vars; jobs must be safe to retry |

### Legacy Quarantine
- `none`

### Verification Commands
- **Test:** `<command>`
- **Static Analysis / Lint:** `<command>`

### Quality Gates (measured by `eng-metrics`)
- **Hotfix max diff:** `50 lines, 3 files` <!-- critical: 30 lines, 2 files -->
- **Max file length:** `400` <!-- critical: 300 -->
- **Forbidden imports:** `**/services/, **/domain/, **/use-cases/, app/Actions/, **/models/, **/repositories/, app/Models/ -> **/routes/, **/routers/, **/controllers/, **/handlers/, **/middlewares/, **/middleware/, app/Http/; **/models/, **/repositories/, app/Models/ -> **/services/, **/domain/, **/use-cases/, app/Actions/` <!-- "src, src -> target, target; ..."; `**/` matches any depth -->
- **Churn window:** `6 months`
- **Coverage:** `<optional; required for critical, e.g. pytest --cov --cov-fail-under=80>`
