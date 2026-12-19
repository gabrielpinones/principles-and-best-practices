## Project Architecture Profile (Layer 2)

- **Maturity:** `standard` <!-- poc | standard | critical -->
- **Stack:** `<e.g., Rust, Python, Go, Bash>`
- **Primary Style:** `functional-core-imperative-shell`

### Layer Map
| Layer | Paths | Active Paradigm | Boundary / Contract |
|---|---|---|---|
| **CLI / Shell** | `src/cli/`, `cmd/` | Fail Fast, POLA (predictable flags & exit codes) | Parse/validate args and stdin strictly; stdout = data, stderr = diagnostics |
| **Core Logic** | `src/core/` | Pure functions, Immutability, KISS/YAGNI | Zero direct filesystem, network, or env reads inside core functions |
| **I/O Adapters** | `src/io/`, `src/adapters/` | Defensive boundaries, Idempotency | Handle timeouts, partial writes, and atomic file operations |

### Legacy Quarantine
- `none`

### Verification Commands
- **Test:** `<e.g., cargo test / pytest>`
- **Lint:** `<e.g., cargo clippy / ruff check>`

### Quality Gates (measured by `eng-metrics`)
- **Hotfix max diff:** `50 lines, 3 files` <!-- critical: 30 lines, 2 files -->
- **Max file length:** `400` <!-- critical: 300 -->
- **Forbidden imports:** `src/core/ -> src/cli/, cmd/, src/io/, src/adapters/` <!-- "src, src -> target, target; ..."; `**/` matches any depth -->
- **Churn window:** `6 months`
- **Coverage:** `<optional; required for critical, e.g. pytest --cov --cov-fail-under=80>`
