---
name: eng-bootstrap
description: Initialize a new repository, service, or standalone module with clean Separation of Concerns macro-boundaries, Twelve-Factor foundations, Fail Fast input boundaries, and a Layer 2 project profile (AGENTS.md + CLAUDE.md) without speculative SOLID or premature DRY. Use ONLY when starting a project/module from scratch or explicitly invoked with /eng-bootstrap. Do NOT use for adding features to existing repos, refactoring, audits, or visual UI styling.
---

# Engineering Bootstrap (`greenfield` Mode)

Initialize structure without over-engineering. Establish macro-boundaries early and defer micro-abstractions until real variation appears.

## Active vs. Suspended Rules
- **Active:** SoC macro-boundaries, Twelve-Factor config, Fail Fast at external boundaries, KISS/YAGNI inside modules.
- **Suspended:** Aggressive DRY (Rule of Three not met), speculative SOLID interfaces/factories, Boy Scout Rule.

## Workflow

### 1. Lock Project Parameters
Before creating files, confirm or state explicit assumptions for:
- **Maturity:** `poc` | `standard` | `critical`
- **Stack & runtime:** language, framework, package manager
- **Primary style:** `functional-core` | `oop-domain` | `modular-monolith` | `component-composition` | `scripts`
- **External boundaries:** HTTP API, CLI args, DB, queues, third-party APIs

If `maturity: poc`, keep layout flat (single entry point + core module) and skip multi-layer scaffolding.

### 2. Generate Layer 2 Project Profile
- Create `./AGENTS.md` containing `## Project Architecture Profile (Layer 2)` tailored to the repo's actual paths (Maturity, Stack, Layer Map, Legacy Quarantine: `none`, Verification Commands, Quality Gates).
- Derive `Forbidden imports` from the dependency direction of the Layer Map. Set thresholds by maturity: `poc` omits size gates; `critical` uses `30 lines, 2 files` for hotfixes, `300` max file length, and a required `Coverage` command.
- Create `./CLAUDE.md` with a single import line (`@./AGENTS.md`) so only one source of truth exists.

### 3. Define Macro-Boundaries (SoC)
Scaffold only directories required for the first working vertical slice:
- **Entry / Boundary:** HTTP routes, CLI parser, webhooks (strict input validation).
- **Domain / Core:** pure business logic, zero imports from HTTP/CLI/DB frameworks.
- **Data / Infra:** persistence, external clients, config loaders.
- **UI (if applicable):** presentational atoms/molecules separated from feature containers and API clients.

Document dependency direction explicitly: outer layers depend inward toward Domain; never allow circular imports.

### 4. Establish Baseline Contracts (Twelve-Factor + Fail Fast)
- Config via environment variables only; add `.env.example` with placeholders, never real secrets.
- Wire one strict boundary validation pattern (schema/types) for external inputs.
- Configure runnable test and lint/typecheck commands matching the Layer 2 profile.

### 5. Anti-Overengineering Gate
Before finishing, remove any speculative boilerplate:
- No interfaces with only 1 concrete implementation (unless required as a test seam for external I/O in `critical` repos).
- No generic repository/factory wrappers before a 2nd concrete provider exists.
- No premature `utils/` abstractions for code used in fewer than 3 places.

### 6. Verify
Run the repo's test and lint/build commands on the initial vertical slice. If the slice has a web UI and `webapp-testing` is installed, use it to load the page and check the first flow in a browser. Report created layout, dependency rules, and explicit assumptions.