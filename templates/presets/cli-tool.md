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