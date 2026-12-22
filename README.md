# Principles & Best Practices for Coding Agents

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A 3-layer engineering rule system for coding agents: Claude Code, Codex, Antigravity CLI, and other tools that read `AGENTS.md`.

It gives the agent a fixed order for resolving conflicts between principles, a set of execution modes (feature, hotfix, refactor, and so on), per-repository rules, and a CLI, `eng-metrics`, that checks each change against declared thresholds.

## Contents

- [Quick Start](#quick-start)
- [Why This Exists](#why-this-exists)
- [Architecture](#architecture)
- [Principle Precedence](#principle-precedence)
- [Execution Modes](#execution-modes)
- [Installation](#installation)
- [Metrics and Quality Gates](#metrics-and-quality-gates)
- [Scope and Companion Skills](#scope-and-companion-skills)
- [Repository Layout](#repository-layout)
- [Development](#development)
- [License](#license)

## Quick Start

```bash
git clone https://github.com/gabrielpinones/principles-and-best-practices.git
cd principles-and-best-practices
./install.sh global                               # rule, skills, and eng-metrics
./install.sh init /path/to/your-repo backend-api  # project profile

cd /path/to/your-repo
eng-metrics audit
```

`global` creates symlinks into the clone, so keep the directory in place. See [Installation](#installation) for the files it changes.

## Why This Exists

Stacking generic clean-code skills causes predictable agent failures:
- **SOLID vs. KISS/YAGNI:** agents generate speculative interfaces and factories for single-use code.
- **Boy Scout Rule vs. Surgical Changes:** agents refactor unrelated code during bugfixes or feature edits.
- **Simplicity vs. Fail Fast:** aggressive line-trimming removes defensive validation at external boundaries.
- **No Legacy Isolation:** "match existing style" propagates broken legacy patterns into new modules.
- **Skill Overlap:** bundled code-review and security prompts collide with dedicated review/security skills.

## Architecture

| Layer | Location | Scope | Responsibility |
|---|---|---|---|
| **Layer 1: Core** | `rules/engineering-core.md` | Global (`CLAUDE.md` / `AGENTS.md`) | Invariants, conflict precedence, 5-mode state machine, legacy quarantine, Layer 2 contract, closing checks. |
| **Layer 2: Project Profile** | `templates/` -> `<repo>/AGENTS.md` | Per repository | Declares `maturity` (`poc`, `standard`, `critical`), path-scoped `Layer Map`, `Legacy Quarantine` paths, `Verification Commands`, and `Quality Gates`. |
| **Layer 3: Mode Skills** | `skills/eng-*/SKILL.md` | On-demand (`/eng-*`) | Heavy phase workflows loaded only when needed (`bootstrap`, `refactor`, `audit`). Only their short descriptions are loaded otherwise. |

## Principle Precedence

When principles collide, Layer 1 enforces this strict order:

1. **Fail Fast & Defensive Boundaries > KISS/YAGNI**: never skip validation at external inputs (API, DB, CLI, webhooks, parsers).
2. **KISS & YAGNI > SOLID**: default to the simplest working implementation.
3. **AHA & Rule of Three > DRY**: prefer duplication over premature or wrong abstractions.
4. **SOLID, GRASP & Composition (On Demand)**: apply at real boundaries, when a 2nd concrete implementation appears, or in explicit `refactor`/`greenfield` modes.

**Reliability defaults (not tie-breakers):** immutability, pure domain logic, CQS, and idempotency on writes/network calls.

## Execution Modes

| Mode | Active | Suspended | Skill |
|---|---|---|---|
| `greenfield` | SoC macro-boundaries, Twelve-Factor, Fail Fast, KISS/YAGNI | Aggressive DRY, speculative SOLID, Boy Scout | `/eng-bootstrap` |
| `feature` *(default)* | Surgical changes, KISS/YAGNI, AHA, Fail Fast, clean legacy boundary | Boy Scout outside scope, structural rewrites | *(none)* |
| `hotfix` | Minimal revertible diff, Fail Fast, Idempotency, observability | DRY, SOLID, cosmetic cleanup | *(optional)* `systematic-debugging` |
| `refactor` | SOLID, GRASP, Composition, LoD, CQS, scoped Boy Scout | Extreme YAGNI, single-function limit (within scope) | `/eng-refactor` |
| `audit` | Read-only structural analysis weighted by `Risk x Change Frequency` | Direct edits, theoretical purism | `/eng-audit` |

## Installation

### Requirements

- Linux with `bash`, `git`, and GNU coreutils. On macOS, `uninstall` needs GNU `realpath`, because it uses `realpath -m`.
- Python 3.8+, standard library only. `install.sh` uses it to edit `AGENTS.md` / `CLAUDE.md`, and `eng-metrics` runs on it.
- `~/.local/bin` in `PATH`, where `eng-metrics` is linked.
- Optional: [`lizard`](https://github.com/terryyin/lizard) for complexity hotspots (`uv tool install lizard`).
- Optional: [`graphify`](https://github.com/Graphify-Labs/graphify) for fan-in/fan-out, forbidden imports, and legacy leakage.

### 1. Global setup (Layers 1 and 3)

```bash
./install.sh global
```

| Agent | Layer 1 rule | Layer 3 skills |
|---|---|---|
| Claude Code | `@` import in `~/.claude/CLAUDE.md` | `~/.claude/skills` |
| Codex | Marked block in `~/.codex/AGENTS.md` | `~/.codex/skills` |
| Antigravity CLI | Marked block in `~/.gemini/AGENTS.md` | Discovered from `~/.agents/skills` |
| Cursor | Not installed | `~/.cursor/skills` |

Agents whose directories do not exist are skipped. If a real directory already sits where a skill link goes, the installer warns and leaves it untouched.

Claude Code reads the rule through a symlink, so edits apply live. Codex and Antigravity get a copy: re-run `./install.sh global` after editing the rule.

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

Removes the symlinks that point into this repo (rule, skills, `eng-metrics`), the `engineering-core.md` import in `~/.claude/CLAUDE.md`, and the marked Layer 1 blocks. Project profiles created with `init` stay in place.

## Metrics and Quality Gates

Three parts, one source of thresholds:

| Part | Where | Measures | Verdict |
|---|---|---|---|
| **Quality Gates** | `### Quality Gates` in `<repo>/AGENTS.md` (Layer 2) | Nothing; declares the thresholds | n/a |
| **`eng-metrics audit`** | `/eng-audit`, `/eng-refactor` baseline | Whole repo: hotspots, file length, change coupling, single-owner files, fan-in/fan-out, forbidden imports, legacy leakage | Report only, exit 0 |
| **`eng-metrics diff --mode <mode>`** | End of `feature` / `hotfix` / `refactor` work (Layer 1 rule) | Current change against the mode and the gates | Exit 1 on any `[FAIL]` |

```bash
eng-metrics audit [--window "3 months"] [--top 15]
eng-metrics diff --mode hotfix                          # working tree vs HEAD
eng-metrics diff --mode feature --base main             # branch + working tree vs merge-base
eng-metrics diff --mode refactor --scope src/billing/   # locked scope
```

`audit` reports:

| Section | Measures | Needs |
|---|---|---|
| Hotspots (commits x lines) | Commits in the window times code lines | `git` |
| Hotspots (commits x complexity) | Commits times total cyclomatic complexity, with the worst function | `lizard` |
| File length | Files over `Max file length` | `git` |
| Change coupling | File pairs that share 3 or more commits; commits touching over 30 files are ignored | `git` |
| Single owner | Files with 3 or more commits where one author email has at least 80% | `git`, 2+ authors |
| Coupling, forbidden imports, legacy leakage | Dependencies between files | `graphify-out/graph.json` |

A section whose optional tool is missing is skipped with an `[INFO]` line. Run `graphify update .` before measuring to refresh the graph.

The profile is read from `AGENTS.md`, or from `CLAUDE.md` when `AGENTS.md` has none. If a profile leaves `Max file length` or `Hotfix max diff` undeclared, the preset value for its maturity applies; `poc` has no preset values. A repo with no profile gets the `standard` preset gates (`400` max file length, `50 lines, 3 files` hotfix max diff) and an `[INFO]` line saying so.

| Check (`diff`) | `poc` | `standard` | `critical` |
|---|---|---|---|
| Quarantined path touched in `feature`; moved, added, or deleted in `hotfix` | FAIL | FAIL | FAIL |
| Quarantined file edited in place in `hotfix` (needs user approval) | WARN | WARN | WARN |
| File outside `--scope` in `refactor` (new test files exempt) | FAIL | FAIL | FAIL |
| `Hotfix max diff` (test files not counted) | WARN | FAIL (`50 lines, 3 files`) | FAIL (`30 lines, 2 files`) |
| New `Forbidden imports` edge on an added line | WARN | FAIL | FAIL |
| Removed validation-like line (`raise`, `throw`, `validate`, `if x is None`, ...) | WARN | WARN | WARN |
| Existing test lines removed, any mode | WARN | WARN | WARN |
| Changed file over `Max file length` | WARN | WARN (`400`) | WARN (`300`) |
| `Coverage` command | optional | optional | required (WARN if missing) |

`poc` declares no size gates by default, so its two size checks run only if the profile sets them.

The validation and test checks are regex heuristics: they flag lines for review and never fail the run. `eng-metrics` does not run the coverage command; it prints it.

`audit` skips docs, data, lockfiles, and test files (including Rust `tests.rs`) for hotspots and file length. `diff` checks test files for removed lines and leaves them out of the hotfix size; inline Rust test modules still count there. File length counts code lines: inline Rust `#[cfg(test)] mod ... { }` blocks and `<style>` blocks in Svelte, Vue and HTML files are left out, in `audit` and in the `diff` length warning. Stylesheets (`.css`, `.scss`, `.sass`, `.less`) are left out of hotspots and file length for the same reason; `audit` lists them in an `[INFO]` line. Inline `<script>` in HTML still counts as code.

### Metrics on an existing repo

1. **Baseline, no setup:** run `eng-metrics audit` at the repo root. It reports hotspots and file length right away, against the `standard` preset gates.
2. **Coupling:** build the graph once with `/graphify` (or `graphify update .` when `graphify-out/graph.json` exists), then re-run `audit` for fan-in/fan-out.
3. **Gates:** add a profile with `./install.sh init <repo> <preset>`, then trim `Layer Map`, `Legacy Quarantine`, and `Forbidden imports` to the repo's real paths. Each rule is `sources -> targets`, comma-separated, rules joined by `;`, e.g. `**/shared/ -> **/features/; backend/**/services/ -> backend/**/controllers/`.
4. **Dry-run a profile** before committing it: `eng-metrics --profile /abs/path/draft.md audit`. Try several presets this way and keep the one whose findings are real.
5. **Per change:** `eng-metrics diff --mode feature --base main` before opening a PR; agents run it automatically through the Layer 1 rule.

## Scope and Companion Skills

The kit works on its own. It leaves these concerns to dedicated tools, so that prompts do not overlap. The `eng-*` skills use some of them when installed.

| Concern | Examples |
|---|---|
| Vulnerability scanning and security review | `security-audit` |
| Line-level PR review, or independent review for `critical` repos | Your agent's review command, a cross-model reviewer |
| Prose and AI-slop cleanup | `antislop`, `stop-slop` |
| Visual UI design | `frontend-design` |
| Structured debugging in `hotfix` mode | `systematic-debugging` ([obra/superpowers](https://github.com/obra/superpowers)) |
| Code graph for coupling and dependency mapping | [`graphify`](https://github.com/Graphify-Labs/graphify) |

### Adding other skills

Layer 1 overrides any installed skill or plugin that contradicts it (`Skill authority` rule). Before installing a new skill, check:

- **Invocation:** does the model auto-invoke it, or does it set `disable-model-invocation: true`? Broad auto-invoked descriptions ("use when writing code") load on most tasks.
- **Principle overlap:** does it restate KISS, YAGNI, SOLID, DRY, Boy Scout, or surgical-change rules? Rules like "match existing style" or "no error handling for impossible scenarios" contradict Legacy Quarantine and Fail Fast.
- **Trigger overlap:** does it duplicate review, security, or audit triggers you already have?

If any answer is yes, prefer manual invocation or skip the skill.

## Repository Layout

```text
principles-and-best-practices/
├── install.sh                  # global, init, uninstall
├── rules/engineering-core.md   # Layer 1
├── templates/                  # Layer 2
│   ├── project-profile.md      # generic preset
│   └── presets/                # backend-api, cli-tool, frontend-ui, fullstack
├── skills/                     # Layer 3
│   ├── eng-audit/
│   ├── eng-bootstrap/
│   └── eng-refactor/
├── scripts/eng-metrics
└── tests/
```

## Development

```bash
python3 -m unittest discover -s tests
```

The tests build temporary git repositories and need only Python and `git`.

## License

[MIT](LICENSE)
