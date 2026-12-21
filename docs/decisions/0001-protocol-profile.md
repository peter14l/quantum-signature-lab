# ADR 0001 — QDS protocol profile selection

- Status: Approved (Educational / Research Profile)
- Date: 2026-12-22
- Decision owners: Dev 1 + Dev 2

## Context
QDS denotes a family of protocols. A simulator must not mix protocol rules or imply a security proof that it does not implement. Before implementing protocol-specific logic, the team must select a single primary-paper profile and trace every implemented rule either to the primary paper or to an explicit educational modelling choice.

> **Important Notice:** The selected profile (`wallden_p1_educational`) is an **educational/research simulation model** and **NOT a formal security proof or production cryptographic scheme**.

## Candidates reviewed
| Candidate | Primary source | Fidelity possible in MVP | Key assumptions | Decision |
|---|---|---|---|---|
| `wallden_p1_educational` | Wallden, Dunjko, Kent, Andersson, *Phys. Rev. A* 91, 042304 (2015), `https://doi.org/10.1103/PhysRevA.91.042304`, `https://arxiv.org/abs/1403.5551` (Protocol P1) | High for single-qubit state/measurement/symmetrization flow; omits optical multiport & finite-key security bounds | Ideal authenticated classical channels; single-qubit BB84 states `{|0⟩, |1⟩, |+⟩, |−⟩}`; no quantum memory; small-`L` educational regime | **Selected** |
| `amiri_2016_kgp` | Amiri, Wallden, Kent, Andersson, *Phys. Rev. A* 93, 032325 (2016), `https://doi.org/10.1103/PhysRevA.93.032325`, `https://arxiv.org/abs/1507.02975` | Moderate (requires full Key-Generation-Protocol post-processing & error-correction/privacy-amplification modelling) | Insecure quantum channels; KGP-derived classical keys; finite-key composable bounds | **Deferred** (future profile candidate) |

## Decision
Approve **`wallden_p1_educational`** as the first QDS protocol profile for Quantum Signature Lab, grounded in **Wallden et al. (2015), Protocol P1**, with explicit educational modelling choices and omissions documented below.

### Rule traceability table

| Rule / Component | Provenance | Details |
|---|---|---|
| Three-party roles (Alice = Signer; Bob & Charlie = Recipients) | Wallden et al. (2015), Protocol P1 | Standard three-party QDS setting with one signer and two recipients. |
| BB84 state preparation (`{|0⟩, |1⟩, |+⟩, |−⟩}`) per candidate message `m` | Wallden et al. (2015), Protocol P1 | Alice prepares independent sequences of BB84 states for each candidate message `m` and keeps the classical state descriptions as `Sig_m`. |
| Immediate projective BB84 measurement (no quantum memory) | Wallden et al. (2015), Protocol P1 | Bob and Charlie measure each received qubit immediately in a randomly chosen `Z` or `X` basis. |
| Unambiguous State Elimination (USE) & mismatch definition | Wallden et al. (2015), Protocol P1 | A mismatch occurs only when a recipient's measurement outcome is orthogonal to (eliminates) Alice's claimed state in the same basis. |
| Recipient symmetrization via random half-record swap | Wallden et al. (2015), Protocol P1 | Bob and Charlie each randomly swap half of their measurement records before signing to prevent repudiation. |
| Signing `(m, Sig_m)` and dual thresholds `0 < s_a < s_v < 0.5` | Wallden et al. (2015), Protocol P1 | Direct recipient checks `mismatch_fraction ≤ s_a`; forwarded recipient checks `mismatch_fraction ≤ s_v`. |
| Attacker models (forgery, impersonation, repudiation) | Wallden et al. (2015), Protocol P1 | Bounded adversarial models testing mismatch rates and symmetrization behaviour under explicit attacker capabilities. |
| Optional `session_id` / nonce freshness binding for replay experiments | **Explicit educational modelling choice** | Added so users can toggle replay protection on/off and observe replay attack outcomes in simulation; not part of the core single-message Protocol P1 paper specification. |
| Finite small-`L` simulation regime | **Explicit educational modelling choice** | Uses small sequence lengths `L` for interactive state-vector/density-matrix inspection and Monte Carlo exploration rather than asymptotic/cryptographic `L`. |
| Ideal single-qubit quantum channels (no optical loss, dark counts, or multi-photon pulses) | **Explicit educational modelling choice** | Simplifies physical QKD optics to pure/mixed qubit states so users can study core QDS mechanics without optical hardware simulation. |
| Ideal authenticated classical channels | **Explicit educational modelling choice** | Classical authentication and secret symmetrization exchange are assumed ideal rather than cryptographically implemented. |
| No composable finite-key security proof / bounds | **Explicit educational modelling choice** | Simulator reports empirical trial statistics and exact single-trial probabilities where derivable; it does not compute or claim formal QDS security bounds. |

## Consequences
- Protocol implementation in `backend/src/qslab/protocols/` must adhere strictly to `wallden_p1_educational` as specified here and in [PROTOCOL_NOTES.md](../PROTOCOL_NOTES.md).
- UI and exported experiment records must clearly display the profile name (`wallden_p1_educational`), its assumptions, and the disclaimer that it is an educational/research simulation model and **not** a formal security proof or production cryptographic scheme.
- `amiri_2016_kgp` remains deferred until a separate ADR reviews and approves its KGP rules and finite-key assumptions.
