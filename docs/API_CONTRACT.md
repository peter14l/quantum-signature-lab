# API contract — initial outline

Base path: `/api/v1`. JSON only. The final OpenAPI schema is generated from Pydantic models and must be checked into CI artifacts or published from the backend build.

## Common metadata
Every experiment result includes:
- `experiment_id`
- `created_at`
- `simulator_version`
- `protocol_profile_id`
- `scenario`
- `seed`
- `trials`
- `assumptions`
- `limitations`

## Experiment request (conceptual)
```json
{
  "protocol_profile_id": "profile-id",
  "scenario": "honest",
  "parameters": {},
  "trials": 1000,
  "seed": 12345,
  "attacker": null
}
```

Attack scenarios require an explicit `attacker` object. Reject unknown fields and invalid limits. Do not accept an absent seed and silently choose one.

## Result semantics
- `empirical_success_rate`: observed count / trials.
- `confidence_interval`: interval method and lower/upper bounds.
- `analytical_probability`: nullable; only populated when a documented derivation applies.
- `security_bound`: nullable; only populated for a named theorem faithfully mapped to the implementation and reviewed.
- `runtime_ms`: measured wall-clock runtime.
- `complexity_notes`: explanatory model, not a fabricated benchmark.

Error responses use `{ "error": { "code": "...", "message": "...", "details": {} } }`.
