---
name: eng-audit
description: Perform a read-only architectural and design-principles audit filtering findings by real impact (Risk x Change Frequency) while respecting project maturity and quarantined legacy zones. Use ONLY for structural/design reviews or when invoked with /eng-audit. Strictly read-only. Do NOT use for vulnerability/pentest scans (use security-audit), prose/AI-slop cleanup (use antislop), or routine line-level PR style reviews.
---

# Engineering Structural Audit (`audit` Mode)

Diagnose architectural debt, boundary failures, and over-abstraction without editing files and without producing theoretical noise.

## Constraints
- **Strictly read-only:** never modify repository files. Only exception: if the user asks to save the report, write it to `docs/auditorias/<YYYY-MM-DD>/eng-audit.md`.
- **No domain overlap:** skip vulnerability scanning (handled by `security-audit`) and cosmetic formatting/naming nitpicks (handled by dedicated code review or `antislop` skills).

## Workflow

### 1. Load Project Profile (Layer 2)
Read `./AGENTS.md` / `./CLAUDE.md` for `## Project Architecture Profile`. If absent, infer stack and boundaries from the repo and state assumptions explicitly.
- No profile: apply the preset Quality Gates for the inferred maturity (`standard`: `400` max file length, `50 lines, 3 files` hotfix; `critical`: `300`, `30 lines, 2 files`; `poc`: none), say so in the report, and list `./install.sh init <repo> <preset>` as a finding. Never leave a gate without a verdict because the profile is missing.
- If `Maturity: poc`, audit **only** P0 boundary/data-loss risks; skip SOLID, DRY, and layering checks.
- Record `Legacy Quarantine` paths so isolated legacy debt is not flagged as urgent unless it leaks into new modules.
- Previous report: if `docs/auditorias/*/eng-audit.md` exists (or the user names one), read the most recent. It turns on repeat mode in the report.

### 2. Collect Metrics
- If `eng-metrics` is on PATH, run `eng-metrics audit` first. Use its numbers instead of inferring them: hotspots (churn x lines and churn x complexity), file length against the gate, change coupling, single owner, fan-in/fan-out, forbidden imports, and legacy leakage.
- Otherwise, inspect churn from git history (most modified files over the last 3-6 months) to weight coupling and cohesion issues by maintenance cost.
- Use complexity x churn as the primary impact weight when present (fall back to churn x lines); treat change-coupling pairs across module boundaries as evidence for the Coupling axis; flag single-owner files that are also hotspots as a maintenance risk worth one finding.
- If `graphify` is installed and `graphify-out/graph.json` is missing or stale, build it with `/graphify` (or `graphify update .`) before `eng-metrics audit`. Use `graphify query`, `graphify path`, `graphify explain` to inspect specific edges. Never build a second code graph with another tool.

### 3. Map the Architecture
Write a mental model of 5-10 lines: entry points, layers, data flow, where state lives. Compare it with `README.md` and architecture docs; each contradiction is an axis 5 finding (documentation drift).

### 4. Audit Across 5 Axes
1. **Boundary Integrity (Highest weight):**
   - Missing Fail Fast / schema validation on external inputs (API, CLI, webhooks, DB reads).
   - Mutating endpoints or background jobs lacking idempotency where retries can occur.
   - Multi-step critical writes missing ACID transaction boundaries.
2. **Layer & Quarantine Violations:**
   - Domain/core importing HTTP, CLI, UI, or direct persistence clients.
   - UI components embedding business rules or direct persistence logic.
   - Quarantined legacy patterns copied into new modules instead of isolated behind an adapter.
3. **High-Churn Coupling & State Risks:**
   - God modules or high-churn files mixing unrelated reasons to change (SRP/GRASP).
   - Cross-module Law of Demeter chains or brittle inheritance hierarchies.
   - Change coupling across module boundaries: files in different modules that always change together indicate hidden coupling.
   - Hidden side effects inside query functions (CQS violations) or shared mutable state.
4. **Over-Abstraction (AHA / YAGNI Violations):**
   - Speculative interfaces/factories with a single implementation and no test-seam justification.
   - Premature DRY merging code that belongs to distinct business domains.
   - Dead code and unreachable features; hand-rolled code the standard library already provides; dependencies doing what the platform or language already does.
5. **Consistency & Hygiene Debt:**
   - Parallel implementations of one concern across modules (parsers, HTTP clients, error handling, normalization, retry rules) where one path diverges and breaks.
   - Blocking I/O or sleeps inside async handlers or hot paths; N+1 queries, unbatched writes, missing indexes on queried columns.
   - High-churn files or critical paths with no tests.
   - README / architecture docs that contradict the code.
   - If the stack's linters or dead-code tools are installed (`cargo clippy`, `ruff`, `knip`, `vulture`, `go vet`), use their output as evidence; note the ones missing and move on.

### 5. Filter by Impact (`Risk x Change Frequency`)
Classify findings strictly:
- **P0 (Critical):** missing boundary validation, data corruption/non-ACID multi-write, broken idempotency on critical paths.
- **P1 (High):** layer violations, legacy leakage, or tight coupling inside high-churn code actively slowing changes; blocking I/O on hot async paths; untested high-churn critical paths.
- **P2 (Watch):** localized structural debt or over-abstraction in moderately changing modules; consistency drift and documentation drift.
- **Acceptable Debt (Do Not Touch):** low-churn stable code violating SOLID/DRY on paper, or properly isolated `Legacy Quarantine` code.

### 6. Report Format
Output a concise report with:
1. **Context:** audited scope, maturity level (declared or inferred), churn window, the metric source (`eng-metrics`, graphify, or manual git), and the architecture mental model from step 3.
2. **Since Last Audit (repeat mode only):** each previous finding marked `resolved` (verified in the code), `open` or `changed`, plus the count of new findings. Keep previous finding titles so they match across reports.
3. **Findings (P0 -> P2):** for each item provide `Severity`, `Effort` (`S`: under an hour; `M`: up to a day; `L`: more), `Location` (`path:line`), `Axis / Principle`, `Concrete Impact` (cite the metric: churn, fan-in, lines), and `Next Mode` (`hotfix`, `feature`, or `/eng-refactor`).
4. **Top Fixes (up to 5):** for the highest-impact findings, a sketch of the change: steps, files touched, and the test that proves it. A few lines each, not code.
5. **Quick Wins:** findings with `Effort: S`, ordered by severity.
   End this section with the estimated lines and dependencies removable across all deletion findings.
6. **Acceptable Debt (Explicitly Ignored):** short list of theoretical issues intentionally skipped to prevent pointless refactors.
7. **Open Questions:** things that look like debt but may be intentional; ask the maintainer instead of guessing.
8. **Companion Reviews (if installed):** recommend `security-audit` for any security concern seen in passing (do not investigate it here). For `Maturity: critical`, recommend the user run `/thermos` (manual-only skill).