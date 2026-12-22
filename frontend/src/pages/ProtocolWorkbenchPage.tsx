import { useState, type FormEvent } from 'react';
import { ApiError, formatRate, runExperiment } from '../api/client';
import type { ExperimentResult } from '../api/types';
import { StateNotice, StatusBadge } from '../components/NoticeBanner';

interface ProtocolWorkbenchPageProps {
  onExperimentComplete: (result: ExperimentResult) => void;
  onOpenResults: () => void;
}

export function ProtocolWorkbenchPage({
  onExperimentComplete,
  onOpenResults,
}: ProtocolWorkbenchPageProps) {
  const [profileId, setProfileId] = useState('wallden_p1_educational');
  const [sequenceLength, setSequenceLength] = useState('16');
  const [sA, setSA] = useState('0.10');
  const [sV, setSV] = useState('0.25');
  const [message, setMessage] = useState<'0' | '1'>('0');
  const [channelNoise, setChannelNoise] = useState('0.00');
  const [bindSessionId, setBindSessionId] = useState(true);
  const [trials, setTrials] = useState('200');
  const [seed, setSeed] = useState('12345');

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ExperimentResult | null>(null);

  const parsedL = Number(sequenceLength);
  const parsedSa = Number(sA);
  const parsedSv = Number(sV);
  const parsedNoise = Number(channelNoise);
  const parsedTrials = Number(trials);
  const parsedSeed = Number(seed);

  const validationErrors: string[] = [];
  if (!Number.isInteger(parsedL) || parsedL < 4 || parsedL > 512 || parsedL % 2 !== 0) {
    validationErrors.push('sequence_length must be an even integer in [4, 512] for half-record symmetrization.');
  }
  if (!Number.isFinite(parsedSa) || parsedSa <= 0 || parsedSa >= 0.5) {
    validationErrors.push('s_a must be in (0, 0.5).');
  }
  if (!Number.isFinite(parsedSv) || parsedSv <= 0 || parsedSv >= 0.5) {
    validationErrors.push('s_v must be in (0, 0.5).');
  }
  if (Number.isFinite(parsedSa) && Number.isFinite(parsedSv) && parsedSa >= parsedSv) {
    validationErrors.push('Thresholds must satisfy 0 < s_a < s_v < 0.5.');
  }
  if (!Number.isFinite(parsedNoise) || parsedNoise < 0 || parsedNoise > 0.5) {
    validationErrors.push('channel_noise must be in [0, 0.5].');
  }
  if (!Number.isInteger(parsedTrials) || parsedTrials < 1 || parsedTrials > 10000) {
    validationErrors.push('trials must be an integer in [1, 10000].');
  }
  if (!Number.isInteger(parsedSeed) || parsedSeed < 0) {
    validationErrors.push('seed must be a non-negative integer (no implicit RNG seed).');
  }

  const isValid = validationErrors.length === 0;

  async function handleRun(e: FormEvent) {
    e.preventDefault();
    if (!isValid) return;

    setLoading(true);
    setError(null);
    try {
      const res = await runExperiment({
        protocol_profile_id: profileId,
        scenario: 'honest',
        parameters: {
          sequence_length: parsedL,
          s_a: parsedSa,
          s_v: parsedSv,
          message: message === '1' ? 1 : 0,
          channel_noise: parsedNoise,
          bind_session_id: bindSessionId,
        },
        trials: parsedTrials,
        seed: parsedSeed,
        attacker: null,
      });
      setResult(res);
      onExperimentComplete(res);
    } catch (err) {
      setError(err instanceof ApiError ? `${err.code}: ${err.message}` : String(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <header className="page-header">
        <h2>Protocol Workbench</h2>
        <p>
          Configure an honest-execution simulation under{' '}
          <span className="mono">wallden_p1_educational</span> (Wallden et al. 2015, Protocol P1).
        </p>
      </header>

      <div className="grid-sidebar">
        <form className="panel" onSubmit={handleRun} aria-labelledby="protocol-config-heading">
          <div className="panel-header">
            <h3 id="protocol-config-heading" className="panel-title">
              Honest Flow Configuration
            </h3>
            <StatusBadge kind="info" label="[HONEST]" />
          </div>

          <div className="form-group">
            <label htmlFor="pw-profile" className="form-label">
              Protocol Profile
            </label>
            <select
              id="pw-profile"
              className="select mono"
              value={profileId}
              onChange={(e) => setProfileId(e.target.value)}
            >
              <option value="wallden_p1_educational">wallden_p1_educational</option>
            </select>
          </div>

          <div className="grid-2">
            <div className="form-group">
              <label htmlFor="pw-seq-len" className="form-label">
                sequence_length (L)
              </label>
              <input
                id="pw-seq-len"
                type="number"
                min={4}
                max={512}
                step={2}
                className="input input--mono"
                value={sequenceLength}
                onChange={(e) => setSequenceLength(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label htmlFor="pw-message" className="form-label">
                Message (m ∈ {'{0, 1}'})
              </label>
              <select
                id="pw-message"
                className="select mono"
                value={message}
                onChange={(e) => setMessage(e.target.value as '0' | '1')}
              >
                <option value="0">0</option>
                <option value="1">1</option>
              </select>
            </div>
          </div>

          <div className="grid-2">
            <div className="form-group">
              <label htmlFor="pw-sa" className="form-label">
                Direct threshold s_a
              </label>
              <input
                id="pw-sa"
                type="number"
                min={0.01}
                max={0.49}
                step={0.01}
                className="input input--mono"
                value={sA}
                onChange={(e) => setSA(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label htmlFor="pw-sv" className="form-label">
                Forward threshold s_v
              </label>
              <input
                id="pw-sv"
                type="number"
                min={0.01}
                max={0.49}
                step={0.01}
                className="input input--mono"
                value={sV}
                onChange={(e) => setSV(e.target.value)}
              />
            </div>
          </div>

          <div className="grid-2">
            <div className="form-group">
              <label htmlFor="pw-trials" className="form-label">
                Trials (N)
              </label>
              <input
                id="pw-trials"
                type="number"
                min={1}
                max={10000}
                step={1}
                className="input input--mono"
                value={trials}
                onChange={(e) => setTrials(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label htmlFor="pw-seed" className="form-label">
                Explicit RNG Seed
              </label>
              <input
                id="pw-seed"
                type="number"
                min={0}
                step={1}
                className="input input--mono"
                value={seed}
                onChange={(e) => setSeed(e.target.value)}
              />
            </div>
          </div>

          <details className="disclosure">
            <summary>Channel &amp; Freshness Assumptions</summary>
            <div style={{ marginTop: '10px' }}>
              <div className="form-group">
                <label htmlFor="pw-noise" className="form-label">
                  Depolarizing channel_noise (0.0 – 0.5)
                </label>
                <input
                  id="pw-noise"
                  type="number"
                  min={0}
                  max={0.5}
                  step={0.01}
                  className="input input--mono"
                  value={channelNoise}
                  onChange={(e) => setChannelNoise(e.target.value)}
                />
                <span className="form-hint">
                  Educational single-qubit depolarizing noise model; optical loss/dark counts are
                  not modelled.
                </span>
              </div>

              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={bindSessionId}
                  onChange={(e) => setBindSessionId(e.target.checked)}
                />
                <span>
                  <span className="mono">bind_session_id</span> (freshness nonce binding)
                </span>
              </label>
            </div>
          </details>

          {!isValid && (
            <div className="state-notice state-notice--error" style={{ marginTop: '12px' }} role="alert">
              <strong>Validation Errors</strong>
              <ul style={{ margin: '6px 0 0', paddingLeft: '18px' }}>
                {validationErrors.map((msg) => (
                  <li key={msg}>{msg}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="btn-row" style={{ marginTop: '14px' }}>
            <button type="submit" className="btn btn--primary" disabled={!isValid || loading}>
              {loading ? 'Running Simulation…' : 'Run Honest Simulation'}
            </button>
          </div>
        </form>

        <div>
          <section className="panel" aria-labelledby="pw-output-heading">
            <div className="panel-header">
              <h3 id="pw-output-heading" className="panel-title">
                Honest Simulation &amp; Recorded Protocol Events
              </h3>
              {result && (
                <button type="button" className="btn btn--sm" onClick={onOpenResults}>
                  Open in Results
                </button>
              )}
            </div>

            {loading && (
              <StateNotice variant="loading" title="Executing honest QDS simulation">
                Running {trials} seeded trials for <span className="mono">{profileId}</span>…
              </StateNotice>
            )}

            {error && (
              <StateNotice variant="error" title="Simulation request failed">
                {error}
              </StateNotice>
            )}

            {!loading && !error && !result && (
              <StateNotice variant="empty" title="No honest simulation run yet">
                Validate parameters on the left and click <strong>Run Honest Simulation</strong>.
                Recorded protocol events from the simulation trace will appear here.
              </StateNotice>
            )}

            {!loading && !error && result && (
              <div>
                <div className="metric-grid">
                  <div className="metric-card">
                    <div className="metric-label">Honest Acceptance</div>
                    <div className="metric-value" style={{ fontSize: '15px' }}>
                      {formatRate(result.empirical_success_rate)}
                    </div>
                    <div className="metric-sub">
                      {result.confidence_interval.method} 95% CI [
                      {result.confidence_interval.lower.toFixed(4)},{' '}
                      {result.confidence_interval.upper.toFixed(4)}]
                    </div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-label">Seed / Trials</div>
                    <div className="metric-value" style={{ fontSize: '15px' }}>
                      {result.seed} / {result.trials}
                    </div>
                    <div className="metric-sub">Runtime: {result.runtime_ms.toFixed(2)} ms</div>
                  </div>
                </div>

                <h4 style={{ fontSize: '13px', margin: '0 0 8px' }}>
                  Recorded Protocol Event Trace (Trial 1)
                </h4>
                {!result.events || result.events.length === 0 ? (
                  <StateNotice variant="empty" title="No event trace returned">
                    The backend completed the Monte Carlo run without per-step event records.
                  </StateNotice>
                ) : (
                  <div className="table-wrap">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Step</th>
                          <th>Actor</th>
                          <th>Action</th>
                          <th>Detail</th>
                          <th>Status</th>
                        </tr>
                      </thead>
                      <tbody>
                        {result.events.map((ev) => (
                          <tr key={`${ev.step}-${ev.actor}-${ev.action}`}>
                            <td className="mono">{ev.step}</td>
                            <td className="mono">{ev.actor}</td>
                            <td>{ev.action}</td>
                            <td style={{ fontSize: '12px' }}>{ev.detail}</td>
                            <td>
                              <StatusBadge kind={ev.status ?? 'info'} />
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
