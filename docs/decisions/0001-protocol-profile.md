# ADR 0001 — QDS protocol profile selection

- Status: Proposed / not approved
- Date: YYYY-MM-DD
- Decision owners: Dev 1 + Dev 2

## Context
QDS denotes a family of protocols. A simulator must not mix protocol rules or imply a security proof that it does not implement.

## Candidates reviewed
| Candidate | Primary source | Fidelity possible in MVP | Key assumptions | Decision |
|---|---|---|---|---|
| To be researched | Add citation | TBD | TBD | Pending |

## Decision
Pending joint review. No protocol-specific implementation may merge until this ADR is approved.

## Consequences
- Quantum primitives can be implemented independently.
- Protocol API remains abstract until profile selection.
- UI must show “protocol profile pending” rather than present toy behaviour as a complete QDS scheme.
