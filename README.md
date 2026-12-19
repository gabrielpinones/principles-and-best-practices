# Principles & Best Practices for Coding Agents

A lightweight, 3-layer engineering rule system for coding agents (Claude Code, Antigravity CLI, and other `AGENTS.md`-compatible tools).

Instead of dumping conflicting software principles into a single prompt, this kit resolves principle collisions via **strict precedence**, treats development phases as a **state machine**, scopes paradigms by **repository layer and maturity**, and loads heavy workflows only **on demand**.

## Why This Exists

Stacking generic clean-code skills causes predictable agent failures:
- **SOLID vs. KISS/YAGNI:** agents generate speculative interfaces and factories for single-use code.
- **Boy Scout Rule vs. Surgical Changes:** agents refactor unrelated code during bugfixes or feature edits.
- **Simplicity vs. Fail Fast:** aggressive line-trimming removes defensive validation at external boundaries.
- **No Legacy Isolation:** "match existing style" propagates broken legacy patterns into new modules.
- **Skill Overlap:** bundled code-review and security prompts collide with dedicated review/security skills.

## 3-Layer Architecture

| Layer | Location | Scope | Responsibility |
|---|---|---|---|
| **Layer 1: Core** | `rules/engineering-core.md` | Global (`CLAUDE.md` / `AGENTS.md`) | Invariants, conflict precedence, 5-mode state machine, legacy quarantine, Layer 2 contract. |
| **Layer 2: Project Profile** | `templates/` -> `<repo>/AGENTS.md` | Per repository | Declares `maturity` (`poc`, `standard`, `critical`), path-scoped `Layer Map`, `Legacy Quarantine` paths, `Verification Commands`, and `Quality Gates`. |
| **Layer 3: Mode Skills** | `skills/eng-*/SKILL.md` | On-demand (`/eng-*`) | Heavy phase workflows loaded only when needed (`bootstrap`, `refactor`, `audit`). Zero startup token overhead on routine edits. |

## Principle Precedence (Conflict Resolution)

When principles collide, Layer 1 enforces this strict order:

1. **Fail Fast & Defensive Boundaries > KISS/YAGNI** — never skip validation at external inputs (API, DB, CLI, webhooks, parsers).
2. **KISS & YAGNI > SOLID** — default to the simplest working implementation.
3. **AHA & Rule of Three > DRY** — prefer duplication over premature or wrong abstractions.
4. **SOLID, GRASP & Composition (On Demand)** — apply at real boundaries, when a 2nd concrete implementation appears, or in explicit `refactor`/`greenfield` modes.

**Reliability defaults (not tie-breakers):** immutability, pure domain logic, CQS, and idempotency on writes/network calls.

## Execution Modes

| Mode | Active | Suspended | Skill |
|---|---|---|---|
| `greenfield` | SoC macro-boundaries, Twelve-Factor, Fail Fast, KISS/YAGNI | Aggressive DRY, speculative SOLID, Boy Scout | `/eng-bootstrap` |
| `feature` *(default)* | Surgical changes, KISS/YAGNI, AHA, Fail Fast, clean legacy boundary | Boy Scout outside scope, structural rewrites | *(none)* |
| `hotfix` | Minimal revertible diff, Fail Fast, Idempotency, observability | DRY, SOLID, cosmetic cleanup | *(optional)* `systematic-debugging` |
| `refactor` | SOLID, GRASP, Composition, LoD, CQS, scoped Boy Scout | Extreme YAGNI, single-function limit (within scope) | `/eng-refactor` |
| `audit` | Read-only structural analysis weighted by `Risk x Change Frequency` | Direct edits, theoretical purism | `/eng-audit` |

## Repository Layout

```text
principles-and-best-practices/
├── install.sh
├── LICENSE
├── README.md
├── rules/
│   └── engineering-core.md
├── scripts/
│   └── eng-metrics
├── templates/
│   ├── project-profile.md
│   └── presets/
│       ├── backend-api.md
│       ├── frontend-ui.md
│       ├── cli-tool.md
│       └── fullstack.md
└── skills/
    ├── eng-bootstrap/SKILL.md
    ├── eng-refactor/SKILL.md
    └── eng-audit/SKILL.md
```

## Requirements

- `bash`, `git`
- `python3` (used by `install.sh` to safely update `AGENTS.md` / `CLAUDE.md`, and by `eng-metrics`; standard library only)
- `~/.local/bin` in `PATH` (where `install.sh` links `eng-metrics`)
- Optional: [`graphify`](https://github.com/safishamsi/graphify) for coupling metrics (fan-in/fan-out, forbidden imports, legacy leakage)
- Standard GNU/POSIX coreutils (`realpath`, `ln`, `grep`)
- A coding agent that reads `CLAUDE.md`, `AGENTS.md`, or `SKILL.md`. `install.sh global` installs Layer 1 for Claude Code, Antigravity CLI, and Codex; Cursor receives only the Layer 3 skills.

## Installation

### 1. Global setup (Layer 1 + Layer 3)

```bash
git clone <your-repo-url> principles-and-best-practices
cd principles-and-best-practices
chmod +x install.sh
./install.sh global
```

Claude Code imports `rules/engineering-core.md` through a symlink, so edits apply live. `~/.gemini/AGENTS.md` and `~/.codex/AGENTS.md` receive a copy between `principles-and-best-practices:layer1` markers: re-run `./install.sh global` after editing the rule.

### 2. Initialize a project (Layer 2)

```bash
./install.sh init /path/to/your-repo backend-api
```

Each preset writes a `## Project Architecture Profile` into `<repo>/AGENTS.md` (appended if the file exists, skipped if a profile is already there) and adds `@./AGENTS.md` to `<repo>/CLAUDE.md`. Presets list the common folder names for each layer as `**/` patterns (`**/routes/`, `**/routers/`, `**/controllers/`, `**/components/`, `**/features/`, ...), where `**/` matches any depth: `**/routers/` covers `backend/src/routers/` and `app/routers/`. Delete the patterns the repo does not use, replace them with exact paths when a name also appears inside another layer (e.g. a `ui/` folder inside each feature), and fill in the stack and commands.

| Preset | Use for | Layer Map it declares |
|---|---|---|
| `generic` *(default)* | Any repo when no preset fits; starting point to customize | Entry/API (Fail Fast, idempotency), Domain/Core (pure logic, CQS, no I/O imports), UI (Atomic, SoC), Data/Infra (ACID/BASE, Twelve-Factor) |
| `backend-api` | HTTP services and APIs (Laravel, FastAPI, Express, Axum, Go) | HTTP (`routes`, `routers`, `controllers`, `middlewares`, `validations`) with request validation, Domain/Actions (CQS, idempotency keys), Persistence (transactions on multi-table writes), Config/Jobs (env config, retry-safe jobs) |
| `frontend-ui` | SPAs, mobile apps, and component libraries (React, Next.js, Vue, Svelte, Astro, Expo) | Atoms/Molecules (`components/ui`, `shared/ui`; no API calls), Features (scoped state), Pages/Screens (thin composition), Shared/Hooks (never import features), Data/Client (validate API responses before UI) |
| `cli-tool` | Command-line tools (Typer, Cobra, clap, commander) | CLI Entry (validate args/flags/env, non-zero exit codes), Core (no argv/stdout/exit), IO (atomic, re-runnable writes), Config (flags > env > file > defaults) |
| `fullstack` | Monorepo with `frontend/` + `backend/` | Frontend UI, features, and shared client code, API boundaries (`routers`, `controllers`, `middlewares`; schemas, auth at entry), Backend Domain (CQS, no framework coupling), Data/Infra (ACID core, BASE cache/async) |

All presets default to `Maturity: standard`, `Legacy Quarantine: none`, and the `standard` Quality Gates; change them per repo.

### 3. Uninstall

```bash
./install.sh uninstall
```

Removes only symlinks that point into this repo (rule, skills, `eng-metrics`) and the marked Layer 1 blocks.

## Metrics & Quality Gates

Three parts, one source of thresholds:

| Part | Where | Measures | Verdict |
|---|---|---|---|
| **Quality Gates** | `### Quality Gates` in `<repo>/AGENTS.md` (Layer 2) | Nothing; declares the thresholds | — |
| **`eng-metrics audit`** | `/eng-audit`, `/eng-refactor` baseline | Whole repo: hotspots (churn x lines), file length, fan-in/fan-out, forbidden imports, legacy leakage | Report only, exit 0 |
| **`eng-metrics diff --mode <mode>`** | End of `feature` / `hotfix` / `refactor` work (Layer 1 rule) | Current change against the mode and the gates | Exit 1 on any `[FAIL]` |

```bash
eng-metrics audit [--window "3 months"] [--top 15]
eng-metrics diff --mode hotfix                          # working tree vs HEAD
eng-metrics diff --mode feature --base main             # branch + working tree vs merge-base
eng-metrics diff --mode refactor --scope src/billing/   # locked scope
```

Measured with `git` and, when present, `graphify-out/graph.json` (resolved edges only; run `graphify update .` first). A gate missing from a declared profile is measured and reported without a verdict. A repo with no profile gets the `standard` preset gates (`400` max file length, `50 lines, 3 files` hotfix max diff) and an `[INFO]` line saying so.

| Check (`diff`) | `poc` | `standard` | `critical` |
|---|---|---|---|
| Quarantined path touched in `feature` / `hotfix` | FAIL | FAIL | FAIL |
| File outside `--scope` in `refactor` (new test files exempt) | FAIL | FAIL | FAIL |
| `Hotfix max diff` | WARN | FAIL (`50 lines, 3 files`) | FAIL (`30 lines, 2 files`) |
| New `Forbidden imports` edge on an added line | WARN | FAIL | FAIL |
| Removed validation-like line (`raise`, `throw`, `validate`, `if x is None`, ...) | WARN | WARN | WARN |
| Existing test lines removed in `refactor` | WARN | WARN | WARN |
| Changed file over `Max file length` | WARN | WARN (`400`) | WARN (`300`) |
| `Coverage` command | — | optional | required (WARN if missing) |

The validation and test checks are regex heuristics: they flag lines for review and never fail the run. `eng-metrics` does not run the coverage command; it prints it.

`audit` skips docs, data, lockfiles, and test files (including Rust `tests.rs`) for hotspots and file length; tests still count in `diff`. File length counts code lines: inline Rust `#[cfg(test)] mod ... { }` blocks and `<style>` blocks in Svelte, Vue and HTML files are left out, in `audit` and in the `diff` length warning. Stylesheets (`.css`, `.scss`, `.sass`, `.less`) are left out of hotspots and file length for the same reason; `audit` lists them in an `[INFO]` line. Inline `<script>` in HTML still counts as code.

### Metrics on an existing repo

1. **Baseline, no setup:** run `eng-metrics audit` at the repo root. It reports hotspots and file length right away, against the `standard` preset gates.
2. **Coupling:** build the graph once with `/graphify` (or `graphify update .` when `graphify-out/graph.json` exists), then re-run `audit` for fan-in/fan-out.
3. **Gates:** add a profile with `./install.sh init <repo> <preset>`, then trim `Layer Map`, `Legacy Quarantine`, and `Forbidden imports` to the repo's real paths. Each rule is `sources -> targets`, comma-separated, rules joined by `;`, e.g. `**/shared/ -> **/features/; backend/**/services/ -> backend/**/controllers/`.
4. **Dry-run a profile** before committing it: `eng-metrics --profile /abs/path/draft.md audit`. Try several presets this way and keep the one whose findings are real.
5. **Per change:** `eng-metrics diff --mode feature --base main` before opening a PR; agents run it automatically through the Layer 1 rule.

## Scope Boundaries (Non-Goals)

This kit has no external skill dependencies. To avoid prompt overlap, it intentionally excludes concerns better handled by dedicated tools or optional companion skills:

| Out-of-Scope Concern | Recommended Companion Type | Examples |
|---|---|---|
| Vulnerability scanning / pentesting | Dedicated security skill | `security-audit` |
| Line-level PR & style review | Dedicated review skill | `thermo-nuclear-review`, `caveman-review` |
| Prose / AI-slop cleanup | Linters or anti-slop skill | `antislop`, `antislop-code`, `stop-slop` |
| Visual UI aesthetics | Frontend design skill | `design-taste-frontend`, `modern-web-guidance`, `impeccable` |

## Companion Skills by Mode (Optional)

The kit works without these. Each fills a role the kit deliberately leaves out; pick one tool per role. The `eng-*` skills call them by name when installed and skip them otherwise. Skills marked `disable-model-invocation: true` (e.g. `thermos`) cannot be called by an agent; `eng-*` recommends them to the user instead.

| Mode / Moment | Companion Role | Examples |
|---|---|---|
| `audit` | Code graph for coupling and dependency mapping | `graphify` (one graph tool per repo; a second one drifts out of sync) |
| `audit` | Security review (excluded from `/eng-audit`) | `security-audit` |
| `refactor` | Diff impact analysis to confirm locked scope | `graphify explain` on each file from `git diff --name-only` |
| `critical` maturity, before merge | Independent or cross-model review | `thermos-agy` (agent-invocable from Bash), `/thermos` (manual only) |
| `feature` / `hotfix` with UI | Browser-level verification | `webapp-testing` |
| `hotfix` | Structured debugging procedure | `systematic-debugging` ([obra/superpowers](https://github.com/obra/superpowers)); install that skill alone, not the full framework |
| Any mode | Commit messages that keep refactor and feature commits separate | `caveman-commit` |

## Adding Other Skills

Layer 1 overrides any installed skill or plugin that contradicts it (`Skill authority` rule). Before installing a new skill, check:

- **Invocation:** does the model auto-invoke it, or does it set `disable-model-invocation: true`? Broad auto-invoked descriptions ("use when writing code") load on most tasks.
- **Principle overlap:** does it restate KISS, YAGNI, SOLID, DRY, Boy Scout, or surgical-change rules? Rules like "match existing style" or "no error handling for impossible scenarios" contradict Legacy Quarantine and Fail Fast.
- **Trigger overlap:** does it duplicate review, security, or audit triggers you already have?

If any answer is yes, prefer manual invocation or skip the skill.

## License

MIT. See [LICENSE](LICENSE).