## Project Architecture Profile (Layer 2)

- **Maturity:** `standard` <!-- poc | standard | critical -->
- **Stack:** `<e.g., React/TS, Next.js, Vue, Svelte, Astro, Expo/React Native>`
- **Primary Style:** `component-composition`

### Layer Map
`**/` matches any depth; delete the patterns this repo does not use.

| Layer | Paths | Active Paradigm | Boundary / Contract |
|---|---|---|---|
| **Atoms & Molecules** | `**/components/ui/`, `**/shared/ui/` | Atomic Design, Composition, Pure props | Stateless/presentational; zero API calls or global store coupling |
| **Organisms / Features** | `**/features/`, `**/modules/`, `**/widgets/` | SoC, Composition over inheritance | Feature-scoped state; compose atoms/molecules |
| **Pages / Routes** | `**/pages/`, `**/screens/`, `**/views/`, `**/app/`, `**/navigation/` | Thin composition layer | Wire data loading and layout; no heavy business transforms |
| **Shared / Hooks** | `**/shared/`, `**/hooks/`, `**/lib/`, `**/utils/` | Pure helpers, Composition | Never imports from features or pages |
| **Data / Client** | `**/api/`, `**/services/`, `**/store/` | Fail Fast, Schema validation | Parse and validate external API responses before UI consumption |

### Legacy Quarantine
- `none`

### Verification Commands
- **Test:** `<e.g., vitest run / jest>`
- **Typecheck / Build:** `<e.g., tsc --noEmit && npm run build>`

### Quality Gates (measured by `eng-metrics`)
- **Hotfix max diff:** `50 lines, 3 files` <!-- critical: 30 lines, 2 files -->
- **Max file length:** `400` <!-- critical: 300 -->
- **Forbidden imports:** `**/components/ui/, **/shared/ui/ -> **/api/, **/services/, **/store/, **/features/; **/shared/, **/hooks/, **/utils/ -> **/features/, **/pages/, **/screens/, **/views/` <!-- "src, src -> target, target; ..."; `**/` matches any depth -->
- **Churn window:** `6 months`
- **Coverage:** `<optional; required for critical, e.g. pytest --cov --cov-fail-under=80>`
