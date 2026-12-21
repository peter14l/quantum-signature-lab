# Quantum Signature Lab — Software Blueprint

**Project code:** SIH26141  
**Organization:** Egreen Quanta  
**Team:** 2 developers  
**Working mode:** OpenCode CLI + Antigravity CLI, with bounded parallel agents  
**Primary objective:** a transparent simulation framework for studying quantum digital-signature (QDS) protocol behaviour and adversarial verification outcomes.

---

## 1. Product definition

Quantum Signature Lab is a research/education application. A user selects a protocol profile, configures a reproducible experiment, runs honest and adversarial trials, and inspects state operations, verification decisions, empirical probabilities, and computational cost.

It is not a production cryptographic library, a real quantum network, or a formal security proof. Classical simulation of quantum states does not itself provide quantum security. The initial release must be honest about this distinction.

### Primary user journeys
1. **Understand a state:** inspect a single-qubit state, apply X/Y/Z or a gate sequence, view the resulting state/density matrix, and measure in a selected basis.
2. **Run an honest signing flow:** configure participants and protocol parameters, simulate distribution/signing/verification, and inspect acceptance statistics.
3. **Run an attack:** select replay, forgery, or impersonation; inspect attacker knowledge/capabilities, trial outcomes, and the assumptions that determine success.
4. **Compare experiments:** run two configurations with fixed seeds and compare mismatch rates, false acceptance/rejection, runtime, and memory estimates.
5. **Export evidence:** download a JSON experiment record and a human-readable CSV summary, including configuration, version, seed, assumptions, and limitations.

## 2. Scope and release boundaries

### MVP (must ship)
- Python state-vector and density-matrix primitives for small systems.
- Pauli X, Y, Z and identity operators; tensor products; projectors; Born-rule projective measurements.
- State validation and numerical tolerance handling.
- A protocol interface with one documented educational QDS profile, implemented only after protocol assumptions are approved.
- Honest signing/verification simulation.
- Replay, forgery, and impersonation attack interfaces with explicit capabilities.
- Monte Carlo experiment runner with deterministic seeds.
- Exact theoretical probability helpers for simple independent-trial models where derivable, clearly separated from empirical estimates.
- Verification metrics, confidence intervals, runtime measurements, JSON/CSV export.
- Web UI with experiment setup, state explorer, run results, attack comparison, and methodology pages.
- CI for Python tests/lint/type checks and frontend lint/type/build.
- GitHub Actions artifacts for test reports and benchmark outputs.

### Explicitly out of scope for MVP
- Production key management, real signing of documents, certificate authorities, PKI integration.
- Claims of unconditional security or a new cryptographic protocol.
- Full fault-tolerant quantum computing, large-scale quantum circuit simulation, or hardware execution.
- Quantum networking hardware, optical components, detector models, or device-independent security.
- Machine-learning threat detection.
- A bespoke C++ simulator before Python correctness and profiling justify it.

### Later / optional
- Qiskit adapter for cross-checking selected circuits or measurements.
- C++ acceleration only after profiling identifies a real bottleneck and a Python reference implementation exists.
- More protocol profiles, noise channels, finite-key analysis, and advanced statistical models after literature review.

## 3. Scientific integrity and protocol decision gate

“Quantum digital signatures” is a family of protocols, not one universal algorithm. Before implementing the protocol layer, the team must select a specific published protocol and record:
- primary paper and version;
- exact protocol steps and message/signature format;
- participants and communication assumptions;
- state preparation and distribution assumptions;
- authentication assumptions;
- recipient symmetrization mechanism, if applicable;
- verification measurements and thresholds;
- attacker capabilities and what information is public/secret;
- security theorem being discussed, including its assumptions;
- which effects are omitted by this simulator.

**Do not silently combine rules from different QDS protocols.** The first profile may be named `bb84_inspired_educational` only if the UI and documentation explicitly state that it is a teaching model, not a faithful implementation of a proven protocol. Prefer a faithful implementation of one primary-paper protocol once the team has reviewed it.

Create `docs/decisions/0001-protocol-profile.md` before implementing protocol-specific logic. A reviewer must be able to trace every rule to the protocol note or mark it as an explicit modelling choice.

## 4. Architecture

```text
Browser
  |
  v
React + TypeScript UI
  | REST / JSON (versioned OpenAPI contract)
  v
FastAPI application layer
  |
  +-- Experiment service / validation
  |
  +-- Protocol interface
  |     +-- Approved QDS profile(s)
  |
  +-- Attack interface
  |     +-- Replay
  |     +-- Forgery
  |     +-- Impersonation
  |
  +-- Analysis
  |     +-- Monte Carlo runner
  |     +-- Probability calculations
  |     +-- Confidence intervals
  |     +-- Complexity/runtime measurements
  |
  +-- Quantum core (NumPy)
        +-- State vectors
        +-- Density matrices
        +-- Pauli operators / projectors
        +-- Tensor products
        +-- Measurement
```

### Repository layout
```text
.
├── AGENTS.md
├── README.md
├── docs/
│   ├── BLUEPRINT.md
│   ├── PROTOCOL_NOTES.md
│   ├── API_CONTRACT.md
│   └── decisions/
├── backend/
│   ├── pyproject.toml
│   ├── src/qslab/
│   │   ├── quantum/
│   │   ├── protocols/
│   │   ├── attacks/
│   │   ├── analysis/
│   │   ├── schemas/
│   │   └── api/
│   └── tests/
├── frontend/
│   ├── package.json
│   └── src/
├── scripts/
└── .github/workflows/
```

## 5. Quantum mathematics and numerical conventions

### State representation
- A pure state is a normalized complex column vector `|ψ⟩` of dimension `2^n`.
- A mixed state is a density matrix `ρ`, Hermitian, positive semidefinite, trace one.
- Use `complex128` by default. Document numerical tolerance centrally (initial candidate `1e-10`, subject to tests).
- Validate dimensions, normalization, Hermiticity, trace, and positivity where feasible.
- Avoid silently renormalizing invalid input. Provide an explicit normalization operation.

### Operators
Pauli matrices:
- `I = [[1,0],[0,1]]`
- `X = [[0,1],[1,0]]`
- `Y = [[0,-i],[i,0]]`
- `Z = [[1,0],[0,-1]]`

Implement operator application, tensor/Kronecker products, and projectors. For a measurement with projectors `{P_k}`, outcome probability is `p_k = Tr(P_k ρ)` (or `⟨ψ|P_k|ψ⟩` for pure states). The post-measurement state for a nonzero-probability outcome is `P_k ρ P_k / p_k`. Validate completeness and orthogonality for projective measurement sets.

### Simulation boundaries
- State-vector simulation scales exponentially in qubit count; expose a configurable hard limit and explain it.
- Density matrices scale as `4^n` entries; enforce a lower limit than state-vector mode.
- Do not allocate large arrays before validating requested dimensions.
- A “shot” is one stochastic measurement sample; distinguish shots from independent Monte Carlo experiments.
- Every random operation receives an injected RNG or seed-derived generator.

## 6. Protocol layer

Define a typed protocol interface rather than hardcoding protocol logic into FastAPI:
- `ProtocolProfile`: metadata, assumptions, supported operations, parameter schema.
- `prepare_distribution(...)`
- `create_signature(...)`
- `verify_signature(...)`
- `describe_security_model(...)`

The interface must return structured events suitable for the UI: state prepared, state transmitted, measurement performed, mismatch counted, signature accepted/rejected. Avoid exposing private implementation state in public API responses unless explicitly marked as simulator-only.

A protocol profile must define:
- message domain and encoding;
- signer and recipient roles;
- distribution/signing flow;
- signature material;
- measurement bases and outcomes;
- mismatch thresholds;
- acceptance/rejection rule;
- how multiple recipients are handled;
- assumptions and excluded physical effects.

## 7. Threat model and attacks

Each attack is a strategy object with explicit capabilities, not an arbitrary “hack” button.

### Replay
Model reuse of a previously valid signature/transcript in a context where freshness, message binding, or session binding should reject it. State exactly which fields the protocol binds. If the selected profile has no freshness/session mechanism, report that replay is not prevented by the model rather than inventing a defence.

### Forgery
Model an attacker attempting to construct a valid signature for a message without authorized signing material. Define attacker knowledge (public transcript, known messages, intercepted states, recipient information) and allowed operations. Report empirical success rate and uncertainty. Do not call a low observed rate a proof of unforgeability.

### Impersonation
Model an attacker claiming to be a legitimate signer or recipient. Define identity authentication assumptions separately from quantum-state verification. A quantum signature check does not automatically authenticate the network identity.

For every attack run, display:
- attacker role and capabilities;
- information available to attacker;
- target message/session;
- protocol parameters and threshold;
- number of trials and seed;
- successes/failures;
- confidence interval;
- assumptions and limitations.

## 8. Probability and evaluation

Keep three concepts separate:
1. **Analytical probability:** derived from an explicitly stated mathematical model.
2. **Empirical probability:** observed successes divided by trials.
3. **Security bound:** a theorem-derived bound for a named protocol and assumptions; only display if implemented and independently reviewed.

For `k` successes in `N` Bernoulli trials, empirical estimate is `k/N`. Include a suitable binomial confidence interval (Wilson interval is acceptable for the UI; exact Clopper–Pearson can be added). Handle `N=0` as invalid.

Verification metrics:
- honest acceptance rate;
- honest rejection / false rejection rate;
- attack acceptance / false acceptance rate;
- mismatch distribution;
- confidence intervals;
- runtime and peak memory where measurable;
- scaling against qubit count, shot count, and trial count.

Complexity reporting:
- State-vector memory: `O(2^n)` complex amplitudes.
- Density-matrix memory: `O(4^n)` complex entries.
- Dense matrix operations: report operation-specific measured/estimated costs; do not claim a single generic complexity for all operations.
- Distinguish asymptotic complexity from measured wall-clock runtime.

## 9. Backend technology

- Python 3.11+ (pin supported range in `pyproject.toml`).
- NumPy for numerical core.
- FastAPI + Pydantic for API/schema.
- pytest for tests; Ruff for lint/format; mypy or pyright for static checks.
- Qiskit is an optional adapter/validation dependency, not required for core execution.
- C++ is not an MVP dependency. Add only after a benchmark-backed performance case.

### Suggested modules
- `quantum/states.py`: pure and mixed state validation/construction.
- `quantum/operators.py`: Pauli matrices, tensor products, operator application.
- `quantum/measurement.py`: projective measurements and post-measurement state.
- `protocols/base.py`: protocol interfaces and result types.
- `protocols/profiles/`: individually documented protocol profiles.
- `attacks/base.py`, `attacks/replay.py`, `attacks/forgery.py`, `attacks/impersonation.py`.
- `analysis/runner.py`: deterministic Monte Carlo orchestration.
- `analysis/probability.py`: empirical and analytical probability utilities.
- `analysis/metrics.py`: rates, intervals, complexity metadata.
- `api/routes/`: versioned REST endpoints.

## 10. Frontend product and UX

### Visual direction
Professional scientific workstation, not a generic AI dashboard:
- restrained neutral canvas, high-contrast typography, one controlled accent colour;
- clear hierarchy, compact but breathable data-dense layouts;
- consistent spacing and typography tokens;
- restrained motion, no decorative gradients/glassmorphism overload;
- use charts only when they communicate distributions, rates, or scaling;
- equations and complex matrices must be legible and copyable;
- colour must not be the only indicator of pass/fail.

### Main navigation
1. **Overview** — project purpose, model limitations, recent experiments.
2. **State Lab** — state vector/density matrix inspector, Pauli controls, basis selection, measurement.
3. **Protocol Workbench** — protocol profile, participants, message, parameters, event timeline.
4. **Attack Studio** — replay/forgery/impersonation configuration and capability disclosure.
5. **Results** — metrics, confidence intervals, mismatch histograms, runtime/scaling.
6. **Methodology** — protocol references, assumptions, mathematical definitions, simulator limits.

### UX requirements
- Start with sensible demo configuration but never auto-run expensive work.
- Use progressive disclosure: basic controls first, advanced assumptions in an expandable panel.
- Show validation before run; disable invalid submission with an explanation.
- Every result panel shows profile, seed, trials, timestamp, and assumptions.
- Include empty, loading, error, and partial-result states.
- Provide accessible keyboard focus, semantic labels, responsive layouts, and non-colour status cues.
- Provide “copy configuration” and JSON/CSV export.
- Avoid fake real-time animations; event playback must be based on actual recorded simulation events.

## 11. API contract outline

All endpoints under `/api/v1`. Return typed JSON with stable error shape.

- `GET /health`
- `GET /api/v1/protocols`
- `GET /api/v1/protocols/{profile_id}`
- `POST /api/v1/state/inspect`
- `POST /api/v1/state/measure`
- `POST /api/v1/experiments`
- `GET /api/v1/experiments/{experiment_id}`
- `GET /api/v1/experiments/{experiment_id}/export?format=json|csv`

Experiment request must include:
- `protocol_profile_id`
- `scenario` (`honest`, `replay`, `forgery`, `impersonation`)
- validated profile parameters
- `trials`
- explicit `seed`
- attacker capability configuration for attack scenarios

Do not add persistence until required. MVP can keep bounded in-memory results with a clear lifetime; export is generated from the immutable experiment record. If persistent storage is added, document retention and data model.

## 12. Testing strategy

### Quantum core
- Pauli matrices are unitary and Hermitian.
- Pauli multiplication identities (including `XY = iZ`, etc.).
- Tensor product dimensions and known basis states.
- State normalization, density-matrix trace/Hermiticity/positivity.
- Projector idempotence, Hermiticity, orthogonality, completeness.
- Born probabilities sum to one.
- Post-measurement state properties.
- Deterministic seeded measurement reproducibility.
- Compare selected small cases against hand calculations and optionally Qiskit.

### Protocol / attacks
- Golden test vectors from the documented protocol profile.
- Honest flow accepts within the declared model.
- Invalid message/signature/session rejected where the profile says so.
- Replay tests must match the exact freshness binding rules.
- Forgery and impersonation tests cover attacker capability boundaries.
- Threshold boundary tests (`<`, `=`, `>`).
- No test should encode an unsupported security claim.

### Analysis / API / UI
- Statistical interval edge cases (0 successes, all successes, one trial).
- Repeated run with same seed is byte-for-byte stable for deterministic outputs.
- API schema validation and error responses.
- Frontend loading/error/empty/result states and keyboard navigation.
- Export round-trip and metadata completeness.

## 13. CI-first workflow and low-resource development

The full build/test pipeline runs in GitHub Actions. Developers should not repeatedly install/build everything locally.

### Pull request checks
- Python dependency install from lockfile.
- Ruff lint/format check.
- Type check.
- pytest with coverage.
- Frontend install from lockfile.
- ESLint, TypeScript check, production build.
- API contract/schema check.
- Upload coverage and build artifacts.

### Scheduled/manual workflows
- Benchmarks on a small fixed matrix, manual dispatch or scheduled weekly.
- Larger Monte Carlo experiments are manual dispatch only and have strict max-trial/qubit limits.
- Save JSON/CSV results as workflow artifacts; do not commit generated output.

### Local expectations
- Lightweight: edit, inspect, and run focused tests only when practical.
- Use `gh workflow run` for remote CI and `gh run watch` to inspect.
- Never require Dev 2's 8 GB machine to run density-matrix or large Monte Carlo jobs.
- CI is not a substitute for scientific review; reviewers inspect equations, assumptions, and protocol traceability.

## 14. Milestones and micro-task plan

### M0 — Repository and decisions
- [ ] Create GitHub repo; protect `main`; add issue/PR templates.
- [ ] Add blueprint, AGENTS, protocol notes, decision record template.
- [ ] Add Python/frontend skeleton and CI workflows.
- [ ] Agree API contract and ownership boundaries.

### M1 — Quantum core (no protocol yet)
- [ ] Define numerical tolerance and dimension limits.
- [ ] Implement state validation and constructors.
- [ ] Implement Pauli operators and operator application.
- [ ] Implement tensor products and projectors.
- [ ] Implement projective measurement and post-measurement state.
- [ ] Add mathematical golden tests.
- [ ] Add optional Qiskit cross-check examples.

### M2 — Protocol selection and honest flow
- [ ] Review primary QDS protocol literature.
- [ ] Write protocol decision record and step-by-step profile specification.
- [ ] Implement typed protocol interface.
- [ ] Implement honest signing/distribution/verification path.
- [ ] Add golden vectors and threshold boundary tests.

### M3 — Attack models and analysis
- [ ] Implement replay with exact session/message-binding semantics.
- [ ] Implement forgery with declared attacker knowledge.
- [ ] Implement impersonation with identity assumptions separated from quantum verification.
- [ ] Add deterministic Monte Carlo runner.
- [ ] Add analytical probability helpers only where derivation is documented.
- [ ] Add Wilson intervals and runtime/memory measurements.

### M4 — API and UI
- [ ] Freeze request/response schemas.
- [ ] Implement health/protocol/state/experiment endpoints.
- [ ] Build design tokens and navigation shell.
- [ ] Build State Lab.
- [ ] Build Protocol Workbench.
- [ ] Build Attack Studio.
- [ ] Build Results and exports.
- [ ] Build Methodology page and limitation disclosures.
- [ ] Add responsive/accessibility pass.

### M5 — Validation and demo
- [ ] Reproducibility audit.
- [ ] Independent review of protocol mapping.
- [ ] Benchmark small/medium configurations in CI.
- [ ] Verify attack scenarios and confidence intervals.
- [ ] Prepare demo dataset/configuration and scripted walkthrough.
- [ ] Final threat-model and claims audit.

## 15. Acceptance criteria for project completion
- A new developer can understand scope and limitations from README + blueprint.
- Quantum primitives are independently tested against mathematical identities.
- One explicitly specified QDS profile can complete an honest simulation.
- Replay, forgery, and impersonation scenarios are reproducible and explain their capabilities.
- Results distinguish analytical probability, empirical rate, and proven security bounds.
- UI makes assumptions and model limitations visible, not hidden in a footnote.
- CI builds and tests both halves without requiring local heavyweight runs.
- No claim of production security or formal proof is made without independent evidence.
