import { StatusBadge } from '../components/NoticeBanner';

export function MethodologyPage() {
  return (
    <div>
      <header className="page-header">
        <h2>Methodology &amp; References</h2>
        <p>
          Primary literature citations, mathematical definitions, numerical simulator limits, and
          separation of empirical simulation from security bounds.
        </p>
      </header>

      <section className="panel" aria-labelledby="meth-citations-heading">
        <div className="panel-header">
          <h3 id="meth-citations-heading" className="panel-title">
            Primary Literature Citations
          </h3>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Profile / Candidate</th>
                <th>Citation</th>
                <th>Links</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td className="mono">wallden_p1_educational</td>
                <td>
                  P. Wallden, V. Dunjko, A. Kent, and E. Andersson,{' '}
                  <em>Quantum digital signatures with quantum-key-distribution components</em>,
                  Physical Review A <strong>91</strong>, 042304 (2015).
                </td>
                <td className="mono" style={{ fontSize: '12px' }}>
                  <a href="https://doi.org/10.1103/PhysRevA.91.042304" target="_blank" rel="noreferrer">
                    DOI
                  </a>{' '}
                  ·{' '}
                  <a href="https://arxiv.org/abs/1403.5551" target="_blank" rel="noreferrer">
                    arXiv:1403.5551
                  </a>
                </td>
                <td>
                  <StatusBadge kind="pass" label="[APPROVED]" />
                </td>
              </tr>
              <tr>
                <td className="mono">amiri_kgp_candidate</td>
                <td>
                  R. Amiri, P. Wallden, A. Kent, and E. Andersson,{' '}
                  <em>Secure quantum signatures using insecure quantum channels</em>, Physical
                  Review A <strong>93</strong>, 032325 (2016).
                </td>
                <td className="mono" style={{ fontSize: '12px' }}>
                  <a href="https://doi.org/10.1103/PhysRevA.93.032325" target="_blank" rel="noreferrer">
                    DOI
                  </a>{' '}
                  ·{' '}
                  <a href="https://arxiv.org/abs/1507.02975" target="_blank" rel="noreferrer">
                    arXiv:1507.02975
                  </a>
                </td>
                <td>
                  <StatusBadge kind="info" label="[DEFERRED]" />
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel" aria-labelledby="meth-math-heading">
        <div className="panel-header">
          <h3 id="meth-math-heading" className="panel-title">
            Mathematical Definitions (Wallden et al. 2015, Protocol P1)
          </h3>
        </div>
        <div className="grid-2">
          <div>
            <h4 style={{ fontSize: '13px', margin: '0 0 6px' }}>BB84 States &amp; Projective USE</h4>
            <p style={{ fontSize: '13px', margin: '0 0 8px' }}>
              Alice prepares independent single-qubit states from{' '}
              <span className="mono">{'{|0⟩, |1⟩, |+⟩, |−⟩}'}</span>, where{' '}
              <span className="mono">|±⟩ = (|0⟩ ± |1⟩)/√2</span>. Recipients measure immediately
              in random <span className="mono">Z</span> or <span className="mono">X</span> basis.
            </p>
            <p style={{ fontSize: '13px', margin: 0 }}>
              Under <strong>Unambiguous State Elimination (USE)</strong>, a projective outcome
              eliminates the orthogonal state in the same basis (e.g., measuring{' '}
              <span className="mono">|0⟩</span> eliminates <span className="mono">|1⟩</span>).
              Conjugate-basis outcomes do not eliminate the claimed state.
            </p>
          </div>
          <div>
            <h4 style={{ fontSize: '13px', margin: '0 0 6px' }}>
              Symmetrization &amp; Verification Thresholds
            </h4>
            <p style={{ fontSize: '13px', margin: '0 0 8px' }}>
              Before signing, Bob and Charlie randomly swap half of their measurement records over
              a classical authenticated secret channel to prevent repudiation.
            </p>
            <p style={{ fontSize: '13px', margin: 0 }}>
              For thresholds <span className="mono">0 &lt; s_a &lt; s_v &lt; 0.5</span>, direct
              verification accepts if <span className="mono">mismatch_fraction ≤ s_a</span>, and
              forwarded verification accepts if <span className="mono">mismatch_fraction ≤ s_v</span>.
            </p>
          </div>
        </div>
      </section>

      <div className="grid-2">
        <section className="panel" aria-labelledby="meth-limits-heading">
          <div className="panel-header">
            <h3 id="meth-limits-heading" className="panel-title">
              Simulator Numerical &amp; Memory Limits
            </h3>
            <StatusBadge kind="info" label="[EXACT COMPLEX128]" />
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <tbody>
                <tr>
                  <th className="mono">MAX_STATEVECTOR_QUBITS</th>
                  <td className="mono">12</td>
                  <td>
                    <span className="mono">O(2^n)</span> complex128 amplitudes (4096 entries max)
                  </td>
                </tr>
                <tr>
                  <th className="mono">MAX_DENSITY_MATRIX_QUBITS</th>
                  <td className="mono">6</td>
                  <td>
                    <span className="mono">O(4^n)</span> complex128 entries (4096 entries max)
                  </td>
                </tr>
                <tr>
                  <th className="mono">tolerance</th>
                  <td className="mono">1e-10</td>
                  <td>Normalization, trace, Hermiticity, unitarity, positivity checks</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: 0 }}>
            No silent fallback from exact state-vector/density-matrix simulation to heuristics is
            permitted.
          </p>
        </section>

        <section className="panel" aria-labelledby="meth-prob-heading">
          <div className="panel-header">
            <h3 id="meth-prob-heading" className="panel-title">
              Empirical Simulation vs. Security Bounds
            </h3>
            <StatusBadge kind="warn" label="[NO OVERCLAIMING]" />
          </div>
          <ol style={{ margin: 0, paddingLeft: '18px', fontSize: '13px' }}>
            <li style={{ marginBottom: '8px' }}>
              <strong>Empirical probability:</strong> Observed successes <span className="mono">k / N</span>{' '}
              with a Wilson score 95% binomial confidence interval. Reflects finite-sample
              simulation under declared parameters.
            </li>
            <li style={{ marginBottom: '8px' }}>
              <strong>Analytical probability:</strong> Closed-form probability derived from an
              explicit mathematical model, populated only when documented.
            </li>
            <li>
              <strong>Formal security bound:</strong> Theorem-derived composable bound for a named
              protocol and physical assumptions. <strong>Empirical simulation is never a formal
              security proof.</strong>
            </li>
          </ol>
        </section>
      </div>
    </div>
  );
}
