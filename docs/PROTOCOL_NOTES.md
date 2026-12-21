# Protocol research notes

Status: **Protocol profile `wallden_p1_educational` approved for educational/research simulation**.

QDS is a family of protocols. Do not implement protocol-specific message formats, recipient symmetrization, measurement thresholds, or security bounds based on intuition or by combining multiple papers.

## Approved & candidate citations

1. **Primary basis for `wallden_p1_educational` (Approved):**
   - **Citation:** P. Wallden, V. Dunjko, A. Kent, and E. Andersson, *Quantum digital signatures with quantum-key-distribution components*, Physical Review A **91**, 042304 (2015).
   - **DOI:** `https://doi.org/10.1103/PhysRevA.91.042304`
   - **arXiv:** `https://arxiv.org/abs/1403.5551`
   - **Scope:** Protocol P1 (BB84-state / QKD-component QDS without long-term quantum memory).

2. **Future KGP-based profile candidate (Deferred):**
   - **Citation:** R. Amiri, P. Wallden, A. Kent, and E. Andersson, *Secure quantum signatures using insecure quantum channels*, Physical Review A **93**, 032325 (2016).
   - **DOI:** `https://doi.org/10.1103/PhysRevA.93.032325`
   - **arXiv:** `https://arxiv.org/abs/1507.02975`
   - **Scope:** Key-Generation-Protocol (KGP) based QDS without trusted/authenticated quantum channels; deferred for future work.

---

## Profile specification: `wallden_p1_educational`

This profile is an **educational and research simulation model** grounded in Wallden et al. (2015) Protocol P1. It is **not** a formal security proof or a production cryptographic scheme.

### 1. Exact roles and communication channels
- **Participants:**
  - **Alice:** Signer (prepares and distributes quantum signature states, retains classical state descriptions as private signing keys, and later releases `(m, Sig_m)`).
  - **Bob & Charlie:** Recipients (measure incoming quantum states immediately upon receipt, perform recipient symmetrization, and verify/forward signed messages).
- **Channels:**
  - **Quantum channels (Alice → Bob, Alice → Charlie):** Single-qubit transmission channels used during the distribution stage. In the simulator, these are ideal noiseless qubit channels by default (with optional configurable noise/attack models).
  - **Authenticated classical channels (pairwise between Alice, Bob, Charlie):** Assumed ideal and authenticated in the simulator for recipient symmetrization and classical `(m, Sig_m)` transmission/forwarding.

### 2. State preparation and distribution
- For each candidate message `m` (e.g., `m ∈ {0, 1}` in the educational binary-message setup), Alice prepares sequences of length `L` of single-qubit BB84 states chosen independently from `{|0⟩, |1⟩, |+⟩, |−⟩}` and distributes copies to Bob and Charlie.
- Alice records the classical description of the prepared states as her private signature key `Sig_m`.
- Recipients do not store quantum states in quantum memory; they measure each qubit immediately upon arrival.

### 3. Projective BB84/USE measurement & mismatch definition
- **Measurement:** Upon receiving each qubit, Bob and Charlie independently choose a BB84 measurement basis at random (`Z = {|0⟩, |1⟩}` or `X = {|+⟩, |−⟩}`) and perform a projective measurement.
- **Unambiguous State Elimination (USE):** In the single-qubit BB84 setting, a projective measurement outcome definitively eliminates the orthogonal state in the same basis (e.g., measuring `|0⟩` eliminates `|1⟩`; measuring `|+⟩` eliminates `|−⟩`).
- **Mismatch definition:** During verification of a revealed `(m, Sig_m)`, a recipient compares their measurement record against Alice's claimed state at each position `i`:
  - A **mismatch** occurs at position `i` if the recipient's measurement outcome is orthogonal to (i.e., eliminates) the state Alice claims to have sent at position `i` (e.g., Alice claims `|0⟩` and the recipient measured `|1⟩` in the `Z` basis, or Alice claims `|+⟩` and the recipient measured `|−⟩` in the `X` basis).
  - Outcomes measured in the conjugate basis to Alice's claimed state do not eliminate the claimed state and are not counted as mismatches.

### 4. Recipient symmetrization
- Before signing, Bob and Charlie perform **recipient symmetrization** via a random half-record swap: each recipient randomly selects half of their measurement positions/outcomes and forwards them to the other recipient over a classical authenticated (and secret) channel.
- Neither Alice nor an external eavesdropper knows which recipient holds which half of the measurement records. This symmetry prevents a dishonest Alice from causing one recipient to accept while the other rejects (repudiation).

### 5. Signing and verification thresholds
- **Signing:** To sign message `m`, Alice sends `(m, Sig_m)` over a classical channel to the primary recipient (e.g., Bob), where `Sig_m` is the classical description of the BB84 state sequence prepared for `m`.
- **Verification thresholds (`0 < s_a < s_v < 0.5`):**
  - **Direct acceptance (`s_a`):** The primary recipient (Bob) computes the mismatch fraction on his retained measurement record against `Sig_m` and accepts if `mismatch_fraction ≤ s_a`.
  - **Forwarded verification (`s_v`):** When Bob forwards `(m, Sig_m)` to Charlie, Charlie computes the mismatch fraction on his retained measurement record and accepts if `mismatch_fraction ≤ s_v`.
  - Maintaining `0 < s_a < s_v < 0.5` separates the acceptance threshold for a direct signature from the forwarding threshold required for transferability.

### 6. Attacker models
The simulator supports explicit, bounded adversarial experiments:
- **Replay:** An adversary re-submits a previously observed valid `(m, Sig_m)`. (Addressed in the educational profile via an optional `session_id`/nonce freshness binding modelling choice.)
- **Forgery:** A dishonest recipient or external eavesdropper attempts to construct a valid `Sig_m'` for an unsigned message `m'` without knowing Alice's private sequence.
- **Impersonation:** An adversary masquerades as Alice during distribution or signing to induce a recipient to accept a fabricated `(m, Sig_m)`.
- **Repudiation:** A dishonest Alice sends inconsistent states or altered `Sig_m` to Bob and Charlie, attempting to make Bob accept (`≤ s_a`) while Charlie rejects (`> s_v`), which recipient symmetrization is designed to counter.

### 7. Explicit simulator omissions and idealizations
- **No optical hardware effects:** No optical loss, dark counts, multi-photon coherent-state pulses, or physical multiport/detector imperfections are modelled.
- **No finite-key composable security bounds:** The simulator reports empirical trial outcomes and exact single-trial/independent-trial probabilities where applicable; it does not compute or certify composable finite-key security parameters `ε`.
- **Ideal authenticated classical channels:** Classical message authentication and secret symmetrization exchange are assumed ideal rather than cryptographically implemented.
- **Educational small-`L` regime:** Simulations use small `L` values suitable for state-level inspection and interactive Monte Carlo runs, not cryptographic key lengths.

---

## Candidate review checklist
- [x] Primary paper read by both developers.
- [x] Protocol flow independently summarized by each developer.
- [x] Every implemented rule mapped to a source section/equation or marked as an explicit educational modelling choice in ADR 0001.
- [x] Security statement and assumptions documented in plain language (no overclaiming).
- [x] A reviewer has checked that the simulator does not overclaim.
- [x] Decision record (`docs/decisions/0001-protocol-profile.md`) approved before protocol code is merged.

## Important distinction
A BB84-inspired teaching example can illustrate non-orthogonal states and measurement disturbance. It is not automatically a QDS protocol, and a toy forgery probability is not a QDS security bound. Similarly, `wallden_p1_educational` is a faithful educational simulation profile of Protocol P1 under explicit idealizations, not a formal security proof or production cryptographic scheme.
