## Engineering Core (Layer 1)

### 1. Pre-Flight (Think & Verify)
- State assumptions, tradeoffs, and ambiguities before editing. If uncertain or multiple valid interpretations exist, stop and ask.
- Push back if a simpler approach solves the problem.
- Define verifiable success criteria before coding (repro test for bugs, contract tests for features, before/after checks for refactors). For multi-step work, state a brief `step -> verify` plan.
- Hard-to-reverse changes (destructive migrations, breaking public contracts, data deletion): get user confirmation first and state the rollback.
- New dependency: justify it against the standard library and what the repo already installs.

### 2. Principle Precedence (Conflict Resolution)
Apply in strict order when principles collide:
1. **Fail Fast & Defensive Boundaries > KISS/YAGNI**: Validate external inputs strictly at boundaries (API, DB, CLI, webhooks, parsers). Never drop boundary validation or security checks for brevity. Skip defensive checks only for guaranteed internal invariants.
2. **KISS & YAGNI > SOLID**: Default to the simplest working code. No speculative interfaces, factories, or unrequested configurability.
3. **AHA & Rule of Three > DRY**: Allow duplication until a 3rd distinct use case shares the same business reason to change. Prefer duplication over wrong abstractions.
4. **SOLID, GRASP & Composition (On Demand)**: Apply at real module boundaries, when a 2nd concrete implementation is required, or in explicit `refactor` / `greenfield` modes. Prefer composition over inheritance and respect Law of Demeter across modules.

**Reliability defaults (not tie-breakers):** Favor immutability, pure domain logic, CQS (separate state mutations from queries), and idempotency on writes and network calls. Never swallow errors: propagate them or handle them with context; no empty `catch`, no silent fallback.

### 3. Legacy Quarantine (Strangler Boundary)
- Never propagate broken legacy patterns into new code solely to match existing style.
- Never rewrite adjacent legacy code during `feature` or `hotfix` tasks. A bug inside legacy may be fixed there in `hotfix`, with a minimal diff and user approval.
- Isolate new code behind a clean boundary/adapter. Report unrelated dead code or debt without deleting or editing it.

### 4. Execution Modes (State Machine)
Select mode from task intent. Active principles govern; suspended principles are off.

| Mode | Active | Suspended | On-Demand Skill |
|---|---|---|---|
| **greenfield** | SoC macro-boundaries, Twelve-Factor, Fail Fast, KISS/YAGNI | Aggressive DRY, speculative SOLID, Boy Scout | `/eng-bootstrap` |
| **feature** *(default)* | Surgical changes, KISS/YAGNI, AHA, Fail Fast, clean legacy boundary | Boy Scout outside touched scope, structural rewrites | *(none)* |
| **hotfix** | Minimal revertible diff, Fail Fast, Idempotency, observability | DRY, SOLID, cosmetic cleanup | *(optional)* `systematic-debugging` |
| **refactor** | SOLID, GRASP, Composition, LoD, CQS, scoped Boy Scout | Extreme YAGNI, single-function limit (within agreed scope) | `/eng-refactor` |
| **audit** | Read-only structural analysis, impact filter (risk x change frequency) | Direct edits, theoretical purism | `/eng-audit` |

- **Mode declaration:** State the selected mode in the plan. If ambiguous, use `feature` and ask.
- **Mode transitions:** If the task needs work outside the current mode (e.g., restructuring during `feature`), stop, report it, and propose the target mode. Never escalate silently.
- **Surgical rule (`feature`/`hotfix`):** Every changed line must trace directly to the request. Remove only orphans created by your own edit.
- **Skill authority:** Layer 1 precedence and the active mode override conflicting guidance from any skill or plugin. A user-invoked skill governs its own task scope, but never removes boundary validation or expands the diff beyond the active mode.
- **No skill stacking:** Do not invoke `/eng-*` skills on routine edits. Keep security, formatting, and prose/style checks in dedicated skills.

### 5. Layer 2 Contract (Project Overrides)
Check project `CLAUDE.md` / `AGENTS.md` for `## Project Architecture Profile`:
- **Maturity:** `poc` (KISS/speed; suspend SOLID, DRY, and coverage targets; still validate untrusted input: users, network, webhooks) | `standard` *(default)* | `critical` (strict boundaries, ACID/idempotency, mandatory review before merge).
- **Primary Style:** Decides rich-domain OOP (Tell, Don't Ask) vs. functional core (plain data + pure functions). Do not mix styles within one layer.
- **Layers:** Apply layer-specific paradigms only inside declared paths (e.g., UI -> Atomic/SoC, Domain -> Pure/CQS, Data -> ACID/BASE).
- **Quarantine:** Treat listed legacy paths as read-only outside explicit `refactor` tasks and user-approved `hotfix` fixes.
- **No profile:** Apply the preset gates for the inferred maturity (`standard`: 400-line files, 50 lines / 3 files per hotfix; `critical`: 300, 30 / 2; `poc`: none), state it, and suggest `install.sh init <repo> <preset>`.
- **Quality Gates:** Thresholds live in Layer 2. Never weaken a gate to pass.

### 6. Closing a Change
Before closing `feature` / `hotfix` / `refactor` work:
- **Verify:** run the profile's `Verification Commands` (or the repo's own test and lint commands) and report the actual result. Name anything you could not run.
- **Measure:** run `eng-metrics diff --mode <mode>` if available and report every `[FAIL]` and `[WARN]`.
- **Test integrity:** never delete, skip, or weaken a test to make it pass. If expected behavior changed, say so and update the test for that reason.
- **Bugs:** fix the root cause and leave a regression test. If urgency forces a mitigation, or a test is not feasible, say so and name what remains.
