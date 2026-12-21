import { useState } from 'react';
import { ApiError, formatComplex, inspectState, measureState } from '../api/client';
import type {
  MeasurementBasis,
  PauliGate,
  StateInspectRequest,
  StateInspectResponse,
  StateMeasureResponse,
  StatePreset,
} from '../api/types';
import { StateNotice, StatusBadge } from '../components/NoticeBanner';

const PRESETS: { value: StatePreset; label: string }[] = [
  { value: '|0>', label: '|0⟩ (computational 0)' },
  { value: '|1>', label: '|1⟩ (computational 1)' },
  { value: '|+>', label: '|+⟩ = (|0⟩ + |1⟩)/√2' },
  { value: '|->', label: '|−⟩ = (|0⟩ − |1⟩)/√2' },
  { value: 'custom', label: 'Custom Bloch (θ, φ)' },
];

const GATES: PauliGate[] = ['I', 'X', 'Y', 'Z', 'H'];
const BASES: MeasurementBasis[] = ['Z', 'X', 'Y'];

export function StateLabPage() {
  const [preset, setPreset] = useState<StatePreset>('|+>');
  const [theta, setTheta] = useState<string>('1.5708');
  const [phi, setPhi] = useState<string>('0');
  const [gates, setGates] = useState<PauliGate[]>([]);

  const [basis, setBasis] = useState<MeasurementBasis>('Z');
  const [shots, setShots] = useState<string>('1000');
  const [seed, setSeed] = useState<string>('42');

  const [inspectLoading, setInspectLoading] = useState(false);
  const [inspectError, setInspectError] = useState<string | null>(null);
  const [inspectResult, setInspectResult] = useState<StateInspectResponse | null>(null);

  const [measureLoading, setMeasureLoading] = useState(false);
  const [measureError, setMeasureError] = useState<string | null>(null);
  const [measureResult, setMeasureResult] = useState<StateMeasureResponse | null>(null);

  const [copiedMatrix, setCopiedMatrix] = useState(false);

  const parsedTheta = Number(theta);
  const parsedPhi = Number(phi);
  const parsedShots = Number(shots);
  const parsedSeed = Number(seed);

  const customAnglesValid =
    preset !== 'custom' ||
    (Number.isFinite(parsedTheta) &&
      Number.isFinite(parsedPhi) &&
      parsedTheta >= 0 &&
      parsedTheta <= Math.PI * 2 &&
      parsedPhi >= 0 &&
      parsedPhi <= Math.PI * 2);

  const measureParamsValid =
    Number.isInteger(parsedShots) &&
    parsedShots >= 1 &&
    parsedShots <= 100000 &&
    Number.isInteger(parsedSeed) &&
    parsedSeed >= 0;

  function buildInspectPayload(): StateInspectRequest {
    if (preset === 'custom') {
      return { theta: parsedTheta, phi: parsedPhi, gates };
    }
    return { preset, gates };
  }

  async function handleInspect() {
    if (!customAnglesValid) return;
    setInspectLoading(true);
    setInspectError(null);
    try {
      const res = await inspectState(buildInspectPayload());
      setInspectResult(res);
    } catch (err) {
      setInspectError(err instanceof ApiError ? `${err.code}: ${err.message}` : String(err));
    } finally {
      setInspectLoading(false);
    }
  }

  async function handleMeasure() {
    if (!customAnglesValid || !measureParamsValid) return;
    setMeasureLoading(true);
    setMeasureError(null);
    try {
      const base = buildInspectPayload();
      const res = await measureState({
        ...base,
        basis,
        shots: parsedShots,
        seed: parsedSeed,
      });
      setMeasureResult(res);
    } catch (err) {
      setMeasureError(err instanceof ApiError ? `${err.code}: ${err.message}` : String(err));
    } finally {
      setMeasureLoading(false);
    }
  }

  function addGate(gate: PauliGate) {
    setGates((prev) => [...prev, gate]);
  }

  function handleCopyMatrix() {
    if (!inspectResult) return;
    const text = inspectResult.density_matrix
      .map((row) => row.map((c) => formatComplex(c, 6)).join('\t'))
      .join('\n');
    void navigator.clipboard?.writeText(text).then(() => {
      setCopiedMatrix(true);
      setTimeout(() => setCopiedMatrix(false), 1800);
    });
  }

  return (
    <div>
      <header className="page-header">
        <h2>State Lab</h2>
        <p>
          Prepare a single-qubit state, apply Pauli or Hadamard operators, inspect state-vector
          and density-matrix representations, and sample projective measurements.
        </p>
      </header>

      <div className="grid-sidebar">
        <section className="panel" aria-labelledby="state-controls-heading">
          <div className="panel-header">
            <h3 id="state-controls-heading" className="panel-title">
              State &amp; Operator Controls
            </h3>
          </div>

          <div className="form-group">
            <label htmlFor="state-preset" className="form-label">
              Initial State Preset
            </label>
            <select
              id="state-preset"
              className="select"
              value={preset}
              onChange={(e) => setPreset(e.target.value as StatePreset)}
            >
              {PRESETS.map((p) => (
                <option key={p.value} value={p.value}>
                  {p.label}
                </option>
              ))}
            </select>
          </div>

          {preset === 'custom' && (
            <div className="grid-2">
              <div className="form-group">
                <label htmlFor="bloch-theta" className="form-label">
                  Polar angle θ (rad)
                </label>
                <input
                  id="bloch-theta"
                  type="number"
                  step="0.01"
                  min={0}
                  max={6.2832}
                  className="input input--mono"
                  value={theta}
                  onChange={(e) => setTheta(e.target.value)}
                />
              </div>
              <div className="form-group">
                <label htmlFor="bloch-phi" className="form-label">
                  Azimuth φ (rad)
                </label>
                <input
                  id="bloch-phi"
                  type="number"
                  step="0.01"
                  min={0}
                  max={6.2832}
                  className="input input--mono"
                  value={phi}
                  onChange={(e) => setPhi(e.target.value)}
                />
              </div>
            </div>
          )}

          {!customAnglesValid && (
            <span className="form-error" role="alert">
              θ and φ must be finite numbers in [0, 2π].
            </span>
          )}

          <div className="form-group">
            <span className="form-label">Apply Gate Sequence (left → right)</span>
            <div className="btn-row" role="group" aria-label="Pauli and Hadamard gates">
              {GATES.map((g) => (
                <button
                  key={g}
                  type="button"
                  className="btn btn--sm mono"
                  onClick={() => addGate(g)}
                >
                  +{g}
                </button>
              ))}
              <button
                type="button"
                className="btn btn--sm"
                onClick={() => setGates((prev) => prev.slice(0, -1))}
                disabled={gates.length === 0}
              >
                Undo
              </button>
              <button
                type="button"
                className="btn btn--sm"
                onClick={() => setGates([])}
                disabled={gates.length === 0}
              >
                Clear
              </button>
            </div>
            <div className="matrix-box" style={{ marginTop: '8px', padding: '8px 10px' }}>
              {gates.length === 0 ? 'Sequence: [Identity / none]' : `Sequence: ${gates.join(' → ')}`}
            </div>
          </div>

          <div className="btn-row" style={{ marginBottom: '18px' }}>
            <button
              type="button"
              className="btn btn--primary"
              onClick={handleInspect}
              disabled={!customAnglesValid || inspectLoading}
            >
              {inspectLoading ? 'Inspecting…' : 'Inspect State'}
            </button>
          </div>

          <hr style={{ border: 0, borderTop: '1px solid var(--border-muted)', margin: '16px 0' }} />

          <div className="form-group">
            <label htmlFor="measure-basis" className="form-label">
              Projective Measurement Basis
            </label>
            <select
              id="measure-basis"
              className="select"
              value={basis}
              onChange={(e) => setBasis(e.target.value as MeasurementBasis)}
            >
              {BASES.map((b) => (
                <option key={b} value={b}>
                  {b} basis
                </option>
              ))}
            </select>
          </div>

          <div className="grid-2">
            <div className="form-group">
              <label htmlFor="measure-shots" className="form-label">
                Shots (1–100,000)
              </label>
              <input
                id="measure-shots"
                type="number"
                min={1}
                max={100000}
                step={1}
                className="input input--mono"
                value={shots}
                onChange={(e) => setShots(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label htmlFor="measure-seed" className="form-label">
                Explicit RNG Seed
              </label>
              <input
                id="measure-seed"
                type="number"
                min={0}
                step={1}
                className="input input--mono"
                value={seed}
                onChange={(e) => setSeed(e.target.value)}
              />
            </div>
          </div>

          {!measureParamsValid && (
            <span className="form-error" role="alert">
              Shots must be an integer in [1, 100000] and seed must be a non-negative integer.
            </span>
          )}

          <div className="btn-row" style={{ marginTop: '8px' }}>
            <button
              type="button"
              className="btn btn--primary"
              onClick={handleMeasure}
              disabled={!customAnglesValid || !measureParamsValid || measureLoading}
            >
              {measureLoading ? 'Measuring…' : 'Run Measurement'}
            </button>
          </div>
        </section>

        <div>
          <section className="panel" aria-labelledby="state-inspect-heading">
            <div className="panel-header">
              <h3 id="state-inspect-heading" className="panel-title">
                State Vector &amp; Density Matrix
              </h3>
              {inspectResult && (
                <button type="button" className="btn btn--sm" onClick={handleCopyMatrix}>
                  {copiedMatrix ? 'Copied ρ' : 'Copy Density Matrix'}
                </button>
              )}
            </div>

            {inspectLoading && (
              <StateNotice variant="loading" title="Computing quantum state">
                Evaluating operators against exact complex128 state representation…
              </StateNotice>
            )}
            {inspectError && (
              <StateNotice variant="error" title="State inspection failed">
                {inspectError}
              </StateNotice>
            )}
            {!inspectLoading && !inspectError && !inspectResult && (
              <StateNotice variant="empty" title="No state inspected yet">
                Select an initial state and optional gate sequence, then click{' '}
                <strong>Inspect State</strong>.
              </StateNotice>
            )}

            {!inspectLoading && !inspectError && inspectResult && (
              <div>
                <div className="metric-grid">
                  <div className="metric-card">
                    <div className="metric-label">Norm ‖ψ‖</div>
                    <div className="metric-value">{inspectResult.norm.toFixed(6)}</div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-label">Trace Tr(ρ)</div>
                    <div className="metric-value">{inspectResult.trace.toFixed(6)}</div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-label">Purity Tr(ρ²)</div>
                    <div className="metric-value">{inspectResult.purity.toFixed(6)}</div>
                  </div>
                </div>

                <div className="form-group">
                  <span className="form-label">State Vector |ψ⟩</span>
                  <div className="matrix-box">
                    [ {inspectResult.state_vector.map((c) => formatComplex(c)).join(',  ')} ]ᵀ
                  </div>
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <span className="form-label">Density Matrix ρ = |ψ⟩⟨ψ|</span>
                  <div className="matrix-box">
                    <div
                      className="matrix-grid"
                      style={{
                        gridTemplateColumns: `repeat(${inspectResult.dimension}, auto)`,
                      }}
                    >
                      {inspectResult.density_matrix.flatMap((row, rIdx) =>
                        row.map((cell, cIdx) => (
                          <span key={`${rIdx}-${cIdx}`}>{formatComplex(cell)}</span>
                        )),
                      )}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </section>

          <section className="panel" aria-labelledby="state-measure-heading">
            <div className="panel-header">
              <h3 id="state-measure-heading" className="panel-title">
                Projective Measurement Outcomes
              </h3>
              {measureResult && (
                <StatusBadge
                  kind="info"
                  label={`[${measureResult.basis} · ${measureResult.shots} shots · seed ${measureResult.seed}]`}
                />
              )}
            </div>

            {measureLoading && (
              <StateNotice variant="loading" title="Sampling projective measurements">
                Running seeded Born-rule sampling…
              </StateNotice>
            )}
            {measureError && (
              <StateNotice variant="error" title="Measurement failed">
                {measureError}
              </StateNotice>
            )}
            {!measureLoading && !measureError && !measureResult && (
              <StateNotice variant="empty" title="No measurement samples yet">
                Choose a measurement basis, shot count, and explicit RNG seed, then click{' '}
                <strong>Run Measurement</strong>.
              </StateNotice>
            )}

            {!measureLoading && !measureError && measureResult && (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Outcome</th>
                      <th>Count</th>
                      <th>Empirical Frequency</th>
                      <th>Born Probability (Exact)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.keys(measureResult.counts).map((outcome) => (
                      <tr key={outcome}>
                        <td className="mono">{outcome}</td>
                        <td className="mono">{measureResult.counts[outcome]}</td>
                        <td className="mono">
                          {(measureResult.empirical_frequencies[outcome] ?? 0).toFixed(4)}
                        </td>
                        <td className="mono">
                          {(measureResult.probabilities[outcome] ?? 0).toFixed(4)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
