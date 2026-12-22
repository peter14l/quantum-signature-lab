# Developer 2 Handoff Guide — Quantum Signature Lab (SIH26141)

**Date:** 2026-12-22  
**Branch:** `main` (synced, CI-verified, branch-protected) + `fix/audit-backend-remediation` (audit fixes ready for PR/merge)  
**Audience:** Developer 2 (Product UX, Frontend & CI/Platform) and AI coding tools (`agy` CLI / Antigravity CLI, OpenCode CLI)

---

## 1. Current State of the Repository (What Dev 1 Has Completed)

All backend milestones (M1–M4), protocol ADR documentation, initial frontend scaffolding, and CI/benchmark workflows are in place, plus the SIH26141 audit remediation on `fix/audit-backend-remediation`:

### Backend (`backend/src/qslab/`)
- **Quantum Core (`qslab.quantum`):**
  - `config.py`, `errors.py`: `SimulationLimits` (`complex128`, tolerance `1e-10`, `DEFAULT_MAX_STATEVECTOR_QUBITS = 12`, `DEFAULT_MAX_DENSITY_MATRIX_QUBITS = 6`) and memory estimators.
  - `states.py`: `StateVector`, `DensityMatrix`, `normalize_state_vector`, `computational_basis_state`, `single_qubit_state`, `density_matrix_from_state_vector`, `maximally_mixed_state`, `bell_state`, `ghz_state`.
  - `operators.py`: `PAULI_I/X/Y/Z`, `HADAMARD`, `CNOT`, `pauli_operator`, `is_unitary`, `is_hermitian`, `tensor_product`, `tensor_state`, `apply_unitary`, `expectation_value`.
  - `measurement.py`: `ProjectiveMeasurement`, `computational_basis_measurement`, `pauli_basis_measurement`, `tensor_measurement`, `measurement_probabilities`, `post_measurement_state`, `measure`, `sample_measurements`.
- **Protocol Layer (`qslab.protocols`):**
  - Approved educational profile `wallden_p1_educational` in `backend/src/qslab/protocols/profiles/wallden_p1_educational.py` (traced to Wallden, Dunjko, Kent, Andersson, *Phys. Rev. A* 91, 042304, 2015, `arXiv:1403.5551`).
  - Default parameters updated to `sequence_length=32, s_a=0.05, s_v=0.10` (keeping `s_v < 0.125`, the expected mismatch rate of a `malicious_bob` forgery).
  - See `docs/PROTOCOL_NOTES.md` and `docs/decisions/0001-protocol-profile.md`.
- **Attack Models (`qslab.attacks`):**
  - `ReplayAttack`, `ForgeryAttack` (`external_guess` / `malicious_bob` with `known_fraction`), and `ImpersonationAttack` (`has_classical_auth` gate separated from quantum verification), each with explicit `AttackerCapabilities`.
- **Analysis & Benchmarks (`qslab.analysis`, `qslab.benchmarks`):**
  - `wilson_interval`, `empirical_rate`, `independent_binomial_tail`, `compute_verification_metrics`, and deterministic `run_monte_carlo` (`SeedSequence`).
  - CLI benchmark (`python -m qslab.benchmarks --trials 1000 --profile wallden_p1_educational --seed 20261222`) in `benchmarks/runner.py` outputs `analytical_probability` and `scaling_summary` (`L in {16, 32, 64}`) in JSON/CSV without `RuntimeWarning`.
- **Schemas & FastAPI (`qslab.schemas`, `qslab.api`):**
  - Pydantic v2 models (`extra="forbid"`) in `backend/src/qslab/schemas/models.py`.
  - `service.py` wires `ForgeryAttackerConfig.known_fraction`, maps `ImpersonationAttackerConfig.strategy` without leaking Alice's private record, and populates `ExperimentResult.analytical_probability` via `independent_binomial_tail` for noiseless runs.
  - Service & routes in `backend/src/qslab/api/{app,routes,service}.py`:
    - `GET /health`
    - `GET /api/v1/protocols`
    - `GET /api/v1/protocols/{profile_id}`
    - `POST /api/v1/state/inspect`
    - `POST /api/v1/state/measure`
    - `POST /api/v1/experiments`
    - `GET /api/v1/experiments/{experiment_id}`
    - `GET /api/v1/experiments/{experiment_id}/export?format=json|csv`

### Frontend (`frontend/`)
- Initial React 18 + TypeScript + Vite 6 application is scaffolded and builds cleanly in CI (`npm run typecheck`, `npm run build`):
  - `frontend/src/api/types.ts` & `frontend/src/api/client.ts`
  - `frontend/src/components/NoticeBanner.tsx`
  - `frontend/src/pages/`: `OverviewPage.tsx`, `StateLabPage.tsx`, `ProtocolWorkbenchPage.tsx`, `AttackStudioPage.tsx`, `ResultsPage.tsx`, `MethodologyPage.tsx`
  - `frontend/src/App.tsx`, `frontend/src/style.css`

### Governance & CI
- `main` branch protection is active (`backend` and `frontend` CI checks required, PR with 1 review required, linear history, no force pushes).
- PR and micro-task templates live in `.github/pull_request_template.md` and `.github/ISSUE_TEMPLATE/micro-task.md`.

---

## 2. Developer 2 Ownership & Non-Negotiable Rules

Read `AGENTS.md`, `prompts/DEV2_MASTER_PROMPT.md`, `docs/BLUEPRINT.md`, and `docs/API_CONTRACT.md` before editing.
- **Primary ownership:** `frontend/**`, `.github/workflows/**`, `scripts/**`, UI documentation, and frontend/API integration tests.
- **Shared files (require Dev 1 review):** `docs/BLUEPRINT.md`, `docs/decisions/0001-protocol-profile.md`, `docs/API_CONTRACT.md`, `.github/workflows/**`.
- **Hard boundary:** Do **not** alter quantum math (`backend/src/qslab/quantum/**`), protocol rules (`backend/src/qslab/protocols/**`), or attack logic (`backend/src/qslab/attacks/**`) without Dev 1 review.
- **Scientific integrity:**
  - Never display a generic "security score" or green "quantum secure" badge.
  - Always distinguish **empirical rate**, **analytical probability**, and **formal security bound**.
  - Every result must visibly show `protocol_profile_id`, `seed`, `trials`, `assumptions`, and `limitations`.
  - Any mock/offline fixture must be explicitly labeled `"Demo data — not a simulation result"`.

---

## 3. Remaining Work for Developer 2

1. **Co-sign Shared Specs:**
   - Review `docs/decisions/0001-protocol-profile.md` (`wallden_p1_educational`) and `docs/API_CONTRACT.md`.
   - Update `docs/API_CONTRACT.md` to document the exact frozen `/api/v1` endpoints, request/response fields, and error payloads implemented in `backend/src/qslab/schemas/models.py`.

2. **Frontend Dev Ergonomics & Lockfile:**
   - Update `frontend/vite.config.ts` to proxy `/api` and `/health` to `http://127.0.0.1:8000` during `npm run dev`.
   - Generate and commit `frontend/package-lock.json` and update `.github/workflows/ci.yml` to use `npm ci` with npm caching.
   - Add real ESLint (`eslint` + TypeScript/React hooks rules) so `npm run lint` checks code quality in addition to `tsc --noEmit`.

3. **UX, Feature & Accessibility Enhancements:**
   - **Experiment Comparison View (`docs/BLUEPRINT.md §1` Journey 4):** Allow selecting two completed experiments (e.g., honest vs. attack, or two noise/threshold configs with fixed seeds) and comparing acceptance/rejection rates, confidence intervals, analytical probabilities (`analytical_probability` is now populated for noiseless runs), mismatch distributions, and runtime side-by-side.
   - **Align Default Protocol Parameters:** Ensure UI default values match `GET /api/v1/protocols/wallden_p1_educational` (`sequence_length: 32, s_a: 0.05, s_v: 0.10`).
   - **Charts & Visualizations:** Add clean, accessible SVG/chart visualizations with explicit axis labels and units for mismatch distributions and parameter/trial scaling.
   - **Offline Mock Fixture Mode:** Add clearly labeled `"Demo data — not a simulation result"` sample fixtures so the UI can be inspected and tested even when the FastAPI backend is not running.
   - **Accessibility & Responsive Audit:** Verify keyboard navigation, ARIA attributes, non-colour status cues, copyable matrices/configs, and responsive behaviour at laptop and narrower widths.

4. **Frontend & API Integration Tests:**
   - Add `vitest` + `@testing-library/react` tests covering loading/empty/error/result states, client-side validation (`0 < s_a < s_v < 0.5`), keyboard tab navigation, and JSON/CSV export formatting (`npm test` runs automatically in `.github/workflows/ci.yml`).
   - Optionally add end-to-end API contract verification against the FastAPI OpenAPI schema in CI.

---

## 4. Local Dev Quickstart (Lightweight)

```bash
# Terminal 1: Start backend API (requires backend/requirements-dev.txt)
PYTHONPATH=backend/src uvicorn qslab.api.app:app --reload --port 8000

# Terminal 2: Start frontend dev server
cd frontend && npm install && npm run dev
```

Always work on feature branches (`git checkout -b feat/<short-name>`) and open PRs (`gh pr create`) — never push directly to `main`.

---

## 5. Ready-to-Use Prompt for `agy` CLI / OpenCode CLI

Paste the following prompt into `agy` CLI or OpenCode CLI from the repository root:

> I am Developer 2 for Quantum Signature Lab. Read `AGENTS.md`, `prompts/DEV2_MASTER_PROMPT.md`, `docs/BLUEPRINT.md`, `docs/API_CONTRACT.md`, and `docs/DEV2_HANDOFF.md` first.
>
> Stay strictly within Dev 2 file ownership (`frontend/**`, `docs/API_CONTRACT.md`, `.github/workflows/ci.yml`, and frontend/API integration tests). Do not modify backend quantum/protocol/attack math.
>
> Create a new feature branch and implement Dev 2's remaining deliverables in small, reviewable commits:
> 1. Add Vite dev proxy (`/api` and `/health` -> `http://127.0.0.1:8000`) in `frontend/vite.config.ts`.
> 2. Add ESLint + Vitest + React Testing Library to `frontend/`, commit `frontend/package-lock.json`, and update `.github/workflows/ci.yml` to use `npm ci` if appropriate.
> 3. Add side-by-side Experiment Comparison, labeled mismatch/scaling SVG charts (with axis labels & units), and clearly labeled `"Demo data — not a simulation result"` offline preview fixtures.
> 4. Add frontend unit/component tests for validation, loading/empty/error/result states, keyboard navigation, and JSON/CSV export.
> 5. Update `docs/API_CONTRACT.md` to match the frozen `/api/v1` schemas in `backend/src/qslab/schemas/models.py`.
>
> Run `npm run lint`, `npm run typecheck`, `npm test`, and `npm run build` in `frontend/`, then open a PR and verify GitHub Actions CI passes.
