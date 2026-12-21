# Protocol research notes

Status: **protocol profile not yet approved**.

QDS is a family of protocols. Do not implement protocol-specific message formats, recipient symmetrization, measurement thresholds, or security bounds based on intuition or by combining multiple papers.

## Required research record
For each candidate protocol, record:
- full bibliographic citation and stable DOI/arXiv/publisher URL;
- protocol version and errata;
- exact roles and communication channels;
- state preparation and distribution;
- signing and verification steps;
- authentication and symmetrization assumptions;
- thresholds and finite-size effects;
- attacker model and theorem assumptions;
- simulator mapping and omitted physics.

## Candidate review checklist
- [ ] Primary paper read by both developers.
- [ ] Protocol flow independently summarized by each developer.
- [ ] Every implemented rule mapped to a source section/equation.
- [ ] Security statement copied into a plain-language assumptions table.
- [ ] A reviewer has checked that the simulator does not overclaim.
- [ ] Decision record approved before protocol code is merged.

## Important distinction
A BB84-inspired teaching example can illustrate non-orthogonal states and measurement disturbance. It is not automatically a QDS protocol, and a toy forgery probability is not a QDS security bound.
