---
name: eng-refactor
description: Execute behavior-preserving structural refactors applying SOLID, GRASP, Composition over Inheritance, Law of Demeter, CQS, and Strangler Fig extraction from legacy quarantine within a locked scope. Use ONLY for explicit refactoring/restructuring tasks or when invoked with /eng-refactor. Do NOT use for routine feature work, hotfixes, formatting-only passes, or read-only audits.
---

# Engineering Refactor (`refactor` Mode)

Restructure code to eliminate real architectural friction while keeping observable behavior unchanged.

## Active vs. Suspended Rules
- **Active:** SOLID (where real variation or coupling exists), GRASP (High Cohesion, Low Coupling, Information Expert), Composition over Inheritance, Law of Demeter, CQS, scoped Boy Scout Rule, Strangler Fig for legacy extraction.
- **Suspended:** Extreme YAGNI (paying real accumulated debt is allowed), single-function edit restriction (within locked scope).

## Workflow

### 1. Load Project Context (Layer 2)
Read `./AGENTS.md` / `./CLAUDE.md` for `## Project Architecture Profile`. If absent, infer stack, boundaries, and verification commands from the repo and state assumptions explicitly before proceeding.
- Check `Maturity` (if `poc`, push back and ask whether refactoring is justified).
- Check `Layer Map` to enforce target boundary rules.
- Check `Legacy Quarantine` to determine if extraction via Strangler Fig is needed.
- Identify `Verification Commands`.

### 2. Lock Scope & Name Concrete Friction
Before touching code, state and confirm:
- **Exact target scope:** files/modules allowed to change.
- **Concrete structural pain:** what breaks or slows changes today (e.g., god class changing for multiple reasons, domain coupled to DB/HTTP, deep Law of Demeter chains, mixed read/write mutations).
- **Non-goals:** explicitly list adjacent code that remains untouched.

Refuse speculative refactors that introduce abstractions without existing friction or a 2nd concrete requirement.

### 3. Safety Net Gate (Mandatory)
- Run verification commands **before** any edit to confirm baseline status. If the baseline is already failing inside target scope, stop and report before refactoring.
- If `eng-metrics` is on PATH, record the baseline fan-in/fan-out and file length of the scoped files from `eng-metrics audit`.
- If target behavior lacks test coverage, write characterization/contract tests first and confirm they pass.
- Never mix new features or behavior changes into a structural refactor commit.

### 4. Apply Structural Transformations Incrementally
Prefer small, reversible steps, running tests after each step:
- **Boundary enforcement:** push framework/IO imports out of Domain; validate external inputs at boundaries.
- **CQS:** split methods that mutate state from methods that query and return data.
- **Composition & LoD:** replace brittle inheritance hierarchies with composed collaborators; eliminate `a.b().c().act()` chains across modules.
- **SOLID on demand:** introduce interfaces/DIP only at real seams (external I/O, multiple implementations, or active variation points).
- **Legacy Quarantine (Strangler Fig):** introduce an adapter/facade over legacy code, route new/migrated callers through the clean boundary, and delete legacy paths only when zero callers remain.

### 5. Post-Refactor Verification
- Run all verification commands (tests, typecheck, lint).
- If `eng-metrics` is on PATH, run `eng-metrics diff --mode refactor --scope <locked paths>`; it must report no `[FAIL]`. Treat `Existing test changed` as a behavior change to justify or revert. Compare fan-in/fan-out with the baseline and report the delta.
- Inspect `git diff` to confirm:
  - Observable behavior and external contracts are preserved.
  - Every modified file sits inside the locked scope.
  - Orphaned imports/helpers created by the refactor are removed.
- If `graphify-out/graph.json` exists, run `graphify update .`, then `graphify explain` on each file from `git diff --name-only` to confirm no dependent outside the locked scope is affected. Never build a second code graph with another tool.
- For `Maturity: critical`, run `thermos-agy` on the diff if it is on PATH; otherwise recommend the user run `/thermos` (manual-only skill).
- List any remaining structural debt discovered outside scope without editing it.
- When committing, keep structural and behavioral changes in separate commits; use `caveman-commit` for the messages if installed.