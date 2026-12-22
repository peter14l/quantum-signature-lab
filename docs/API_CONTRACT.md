# API Contract — `/api/v1` (Frozen Schemas)

Base path: `/api/v1` (plus `GET /health` at root). JSON only, except `GET /api/v1/experiments/{experiment_id}/export?format=csv` which returns `text/csv`.
All request models use Pydantic v2 with `ConfigDict(extra="forbid")`: unknown fields are rejected with `422 REQUEST_VALIDATION_ERROR`.

Source of truth:
- Schemas: `backend/src/qslab/schemas/models.py`
- Routes: `backend/src/qslab/api/routes.py`
- Error handlers: `backend/src/qslab/api/app.py`

---

## Error Envelope

All `4xx`/`5xx` errors return:
```json
{
  "error": {
    "code": "REQUEST_VALIDATION_ERROR | VALIDATION_ERROR | NOT_FOUND | SIMULATION_ERROR | INTERNAL_ERROR",
    "message": "Human-readable description",
    "details": {}
  }
}
```

---

## Endpoints

### 1. `GET /health`
Returns service health and simulator version (`HealthResponse`):
```json
{
  "status": "ok",
  "version": "0.1.0"
}
```

### 2. `GET /api/v1/protocols`
Returns `list[ProtocolProfileSummary]`:
- `profile_id: string`
- `name: string`
- `status: string`
- `citation: string | null`
- `summary: string`

### 3. `GET /api/v1/protocols/{profile_id}`
Returns `ProtocolProfileDetail` (extends `ProtocolProfileSummary`):
- `roles: string[]`
- `default_parameters: object`
- `assumptions: string[]`
- `limitations: string[]`

### 4. `POST /api/v1/state/inspect`
Request (`StateInspectRequest`):
- `preset?: "|0>" | "|1>" | "|+>" | "|->"` (mutually exclusive with `theta`/`phi`)
- `theta?: number`, `phi?: number` (finite reals; both required when `preset` is omitted)
- `gates: ("I" | "X" | "Y" | "Z" | "H")[]` (default `[]`, max length `64`)

Response (`StateInspectResponse`):
- `num_qubits: number`, `dimension: number`
- `state_vector: { real: number, imag: number }[]`
- `density_matrix: { real: number, imag: number }[][]`
- `norm: number`, `trace: number`, `purity: number`
- `memory_bytes: { statevector: number, density_matrix: number } | null`

### 5. `POST /api/v1/state/measure`
Request (`StateMeasureRequest`, extends state inputs):
- `basis: "Z" | "X" | "Y"`
- `shots: number` (integer, `1 <= shots <= 100000`, booleans rejected)
- `seed: number` (integer, `seed >= 0`, booleans rejected)

Response (`StateMeasureResponse`):
- `basis: "Z" | "X" | "Y"`
- `shots: number`, `seed: number`
- `counts: Record<string, number>`
- `probabilities: Record<string, number>` (exact Born probabilities)
- `empirical_frequencies: Record<string, number>`

### 6. `POST /api/v1/experiments`
Request (`ExperimentRequest`):
- `protocol_profile_id: string` (non-empty)
- `scenario: "honest" | "replay" | "forgery" | "impersonation"`
- `parameters: WalldenP1Parameters`:
  - `sequence_length: number` (even integer, `4 <= sequence_length <= 512`)
  - `s_a: number`, `s_v: number` (`0.0 < s_a < s_v < 0.5`, finite)
  - `message: 0 | 1` (integer)
  - `channel_noise: number` (`0.0 <= channel_noise <= 0.5`, finite)
  - `bind_session_id: boolean` (default `true`)
- `trials: number` (integer, `1 <= trials <= 10000`)
- `seed: number` (integer, `seed >= 0`; required, no implicit RNG seed)
- `attacker: AttackerConfig | null`:
  - Must be `null` when `scenario == "honest"`.
  - Required when `scenario != "honest"`, with `attacker.type == scenario`:
    - `replay`: `{ type: "replay", target_session_bound: boolean, intercepted_message: 0 | 1 }`
    - `forgery`: `{ type: "forgery", forged_message: 0 | 1, known_fraction: number (0..1), strategy: "random_guess" | "partial_knowledge" }`
    - `impersonation`: `{ type: "impersonation", target_role: "alice", spoof_authenticated_channel: boolean, strategy: "random_states" | "basis_guessing" }`

Response (`ExperimentResult`):
- `experiment_id: string`, `created_at: string`, `simulator_version: string`
- `protocol_profile_id: string`, `scenario: ScenarioType`, `seed: number`, `trials: number`
- `assumptions: string[]`, `limitations: string[]`
- `parameters: object | null`, `attacker: object | null`
- `empirical_success_rate: number`
- `accepted_count: number | null`, `rejected_count: number | null`, `rejection_rate: number | null`
- `confidence_interval: { method: string, confidence_level: number, lower: number, upper: number }`
- `analytical_probability: number | null` (only populated when a documented closed-form derivation applies)
- `security_bound: number | null` (only populated for a named theorem faithfully mapped and reviewed)
- `mismatch_distribution: { label: string, count: number, fraction: number | null }[] | Record<string, number> | null`
- `runtime_ms: number`, `peak_memory_bytes: number | null`, `complexity_notes: string`
- `events: { step: number, actor: string, action: string, detail: string, status: "pass" | "fail" | "warn" | "info" | null }[] | null`

### 7. `GET /api/v1/experiments/{experiment_id}`
Returns the stored `ExperimentResult` or `404 NOT_FOUND`.

### 8. `GET /api/v1/experiments/{experiment_id}/export?format=json|csv`
Exports the stored immutable `ExperimentResult` as formatted JSON (`application/json`) or two-column `field,value` CSV (`text/csv`).
