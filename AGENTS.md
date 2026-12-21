# AGENTS.md — repository-wide operating rules

## Mission
Build a rigorous, reproducible **simulation and research workbench** for quantum digital-signature concepts. Do not build a production signing product and do not claim formal security unless a peer-reviewed proof for the exact implemented protocol and assumptions is documented.

## Read first
1. `docs/BLUEPRINT.md`
2. `docs/PROTOCOL_NOTES.md`
3. The relevant package README / module docstrings
4. Existing tests before changing behaviour

## Non-negotiable engineering rules
- Big tasks must be decomposed into reviewable micro-tasks. One PR should solve one coherent concern.
- Do not invent protocol details. If a protocol rule is unclear, create a decision record / issue and stop implementation of that rule.
- Keep the protocol specification separate from the simulator implementation.
- Label approximations, idealizations, and unsupported physical effects explicitly.
- Use deterministic seeds and explicit configuration objects. Never use hidden global RNG state.
- Validate inputs at module boundaries; fail loudly with actionable messages.
- Prefer small pure functions and typed domain models over clever abstractions.
- No silent fallback from exact state-vector/density-matrix simulation to a heuristic.
- No “security score” or vague green check. Report measurable quantities and assumptions.
- Do not describe empirical simulation as a proof of security.
- Avoid needless dependencies and heavyweight local tasks. CI is the source of truth for full test/build jobs.
- Never commit generated caches, secrets, local environment files, datasets with unclear licenses, or benchmark output unless intentionally versioned.
- No TODO-only stubs in a completed PR. Unsupported functionality must be clearly marked in the UI and docs.
- Accessibility, responsive behaviour, keyboard navigation, loading/error/empty states, and readable scientific notation are required.

## Team ownership
- **Dev 1 — Quantum/simulation backend:** state representations, operators, measurement, protocol engine, attack models, statistical analysis, Python API, backend tests.
- **Dev 2 — Product/UI/platform:** design system, frontend, experiment configuration/results UX, API integration, documentation UX, CI/workflow integration tests. Dev 2 may add backend integration tests but must not alter protocol mathematics without Dev 1 review.
- Shared files (`docs/BLUEPRINT.md`, protocol definitions, API schemas, CI workflows) require review from both developers.

## Parallel-agent rules
Agents may work in parallel only on bounded tasks with explicit file ownership. Do not have two agents edit the same file simultaneously.
- Quantum core agent: `backend/src/qslab/quantum/**`, matching tests.
- Protocol agent: `backend/src/qslab/protocols/**`, matching tests; must follow approved protocol decision.
- Attack/statistics agent: `backend/src/qslab/attacks/**`, `backend/src/qslab/analysis/**`.
- Frontend agent: `frontend/**`.
- Docs/CI agent: `docs/**`, `.github/**`, `scripts/**`, unless a task explicitly assigns otherwise.
Integrating agent owns API contracts and resolves conflicts. Agents must report files changed, tests run, assumptions, and unresolved issues.

## Definition of done
- Acceptance criteria in the issue are met.
- Unit tests cover normal, boundary, invalid, and adversarial cases where relevant.
- Reproducibility test proves identical configuration + seed yields identical results.
- API/schema changes are documented and frontend contract updated.
- No unsupported security claim appears in code, UI, docs, or demo narration.
- CI passes; no requirement to run full builds locally.
- PR description includes: intent, design, files, tests/CI, limitations, screenshots for UI changes.

## Commit and PR conventions
- Conventional commits: `feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `ci:`.
- Small PRs; no direct pushes to `main`.
- Never merge a PR with failing required checks.
