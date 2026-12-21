# Quantum Signature Lab

A reproducible, research-oriented simulation workbench for studying quantum digital-signature (QDS) protocol behaviour, verification thresholds, and adversarial scenarios.

> **Research simulator, not a production cryptographic library.** The initial protocol profile is an explicitly educational BB84-inspired model. Its outputs are empirical/model-specific results, not a security proof or a claim that classical simulation provides quantum security.

## Goals
- Make quantum-state operations inspectable: state vectors/density matrices, Pauli operators, projectors, and measurement outcomes.
- Separate the quantum simulation engine from protocol rules, attack models, statistical analysis, and the UI.
- Compare honest verification with replay, forgery, and impersonation attempts under declared assumptions.
- Make every experiment reproducible from a configuration and seed.
- Keep developer machines light; use GitHub Actions for CI, tests, builds, and benchmark artifacts.

## Quick start
See [`docs/BLUEPRINT.md`](docs/BLUEPRINT.md) for the system specification and [`AGENTS.md`](AGENTS.md) for mandatory agent rules.

The repository bootstrap helper creates a GitHub repository with `gh` after you authenticate:
```bash
bash scripts/create-github-repo.sh quantum-signature-lab private
```
This command creates the remote and pushes the current branch. It does not run builds.

## Trust and security boundaries
- No private keys, credentials, or real-world signing service are handled.
- Do not use this project to make claims about production security.
- Every result must state protocol profile, attacker capabilities, sample count, random seed, and statistical uncertainty.
- Never label a toy model “quantum secure”.
