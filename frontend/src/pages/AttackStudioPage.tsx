import { useState, type FormEvent } from 'react';
import { ApiError, formatRate, runExperiment } from '../api/client';
import type { AttackerConfig, ExperimentResult } from '../api/types';
import { StateNotice, StatusBadge } from '../components/NoticeBanner';

type AttackKind = 'replay' | 'forgery' | 'impersonation';

interface AttackStudioPageProps {
  onExperimentComplete: (result: ExperimentResult) => void;
  onOpenResults: () => void;
}

const ATTACK_CAPABILITY_DOCS: Record<
  AttackKind,
  {
    title: string;
    capabilities: string[];
    informationAvailable: string[];
    notModelled: string;
  }
> = {
  replay: {
    title: 'Replay Attack',
    capabilities: [
      'Passively intercepts a previously accepted classical (m, Sig_m) transcript.',
      'Re-submits the intercepted signature in a new verification session.',
    ],
    informationAvailable: [
      'Full classical description Sig_m for a previously signed message m.',
      'No access to Bob/Charlie private measurement bases or symmetrization split.',
    ],
    notModelled: 'Does not model cryptographic MAC breaking; tests session_id freshness binding.',
  },
  forgery: {
    title: 'Forgery Attack',
    capabilities: [
      'Attempts to produce a valid signature Sig_m′ for an unsigned message m′ ≠ m.',
      'Can either guess BB84 states at random or exploit a declared fraction of leaked positions.',
    ],
    informationAvailable: [
      'Public protocol parameters (L, s_a, s_v) and target message m′.',
      'Optional known_fraction ∈ [0, 1] of Alice’s private state sequence (explicitly configured).',
    ],
    notModelled: 'Does not model coherent joint-state attacks across all L qubits simultaneously.',
  },
  impersonation: {
    title: 'Impersonation Attack',
    capabilities: [
      'Masquerades as Alice during distribution/signing to induce Bob or Charlie to accept.',
      'Optional flag to test what happens if authenticated classical channel assumption fails.',
    ],
    informationAvailable: [
      'No access to Alice’s true private key unless channel authentication is explicitly spoofed.',
      'Public protocol thresholds (s_a, s_v) and sequence_length L.',
    ],
    notModelled: 'Separates classical identity/authentication assumptions from quantum state verification.',
  },
};

export function AttackStudioPage({
  onExperimentComplete,
  onOpenResults,
}: AttackStudioPageProps) {
  const [attackKind, setAttackKind] = useState<AttackKind>('replay');
  const [sequenceLength, setSequenceLength] = useState('16');
  const [sA, setSA] = useState('0.10');
  const [sV, setSV] = useState('0.25');
  const [channelNoise, setChannelNoise] = useState('0.00');
  const [bindSessionId, setBindSessionId] = useState(true);
  const [trials, setTrials] = useState('200');
  const [seed, setSeed] = useState('67890');

  // Replay-specific
  const [interceptedMessage, setInterceptedMessage] = useState<'0' | '1'>('0');

  // Forgery-specific
  const [forgedMessage, setForgedMessage] = useState<'0' | '1'>('1');
  const [forgeryStrategy, setForgeryStrategy] = useState<'random_guess' | 'partial_knowledge'>(
    'random_guess',
  );
  const [knownFraction, setKnownFraction] = useState('0.00');

  // Impersonation-specific
  const [spoofChannel, setSpoofChannel] = useState(false);
  const [impersonationStrategy, setImpersonationStrategy] = useState<
    'random_states' | 'basis_guessing'
  >('random_states');

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ExperimentResult | null>(null);

  const parsedL = Number(sequenceLength);
  const parsedSa = Number(sA);
  const parsedSv = Number(sV);
  const parsedNoise = Number(channelNoise);
  const parsedTrials = Number(trials);
  const parsedSeed = Number(seed);
  const parsedKnownFraction = Number(knownFraction);

  const validationErrors: string[] = [];
  if (!Number.isInteger(parsedL) || parsedL < 4 || parsedL > 512 || parsedL % 2 !== 0) {
    validationErrors.push('sequence_length must be an even integer in [4, 512].');
  }
  if (!Number.isFinite(parsedSa) || !Number.isFinite(parsedSv) || parsedSa <= 0 || parsedSa >= parsedSv || parsedSv >= 0.5) {
    validationErrors.push('Thresholds must satisfy 0 < s_a < s_v < 0.5.');
  }
  if (!Number.isFinite(parsedNoise) || parsedNoise < 0 || parsedNoise > 0.5) {
    validationErrors.push('channel_noise must be in [0, 0.5].');
  }
  if (!Number.isInteger(parsedTrials) || parsedTrials < 1 || parsedTrials > 10000) {
    validationErrors.push('trials must be an integer in [1, 10000].');
  }
  if (!Number.isInteger(parsedSeed) || parsedSeed < 0) {
    validationErrors.push('seed must be a non-negative integer.');
  }
  if (
    attackKind === 'forgery' &&
    (!Number.isFinite(parsedKnownFraction) || parsedKnownFraction < 0 || parsedKnownFraction > 1)
  ) {
    validationErrors.push('known_fraction must be in [0, 1].');
  }

  const isValid = validationErrors.length === 0;
  const doc = ATTACK_CAPABILITY_DOCS[attackKind];

  function buildAttackerConfig(): AttackerConfig {
    if (attackKind === 'replay') {
      return {
        type: 'replay',
        target_session_bound: bindSessionId,
        intercepted_message: interceptedMessage === '1' ? 1 : 0,
      };
    }
    if (attackKind === 'forgery') {
      return {
        type: 'forgery',
        forged_message: forgedMessage === '1' ? 1 : 0,
        known_fraction: forgeryStrategy === 'random_guess' ? 0 : parsedKnownFraction,
        strategy: forgeryStrategy,
      };
    }
    return {
      type: 'impersonation',
      target_role: 'alice',
      spoof_authenticated_channel: spoofChannel,
      strategy: impersonationStrategy,
    };
  }

  async function handleRun(e: FormEvent) {
    e.preventDefault();
    if (!isValid) return;

    setLoading(true);
    setError(null);
    try {
      const res = await runExperiment({
        protocol_profile_id: 'wallden_p1_educational',
        scenario: attackKind,
        parameters: {
          sequence_length: parsedL,
          s_a: parsedSa,
          s_v: parsedSv,
          message: 0,
          channel_noise: parsedNoise,
          bind_session_id: bindSessionId,
        },
        trials: parsedTrials,
        seed: parsedSeed,
        attacker: buildAttackerConfig(),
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
        <h2>Attack Studio</h2>
        <p>
          Evaluate bounded adversarial scenarios (replay, forgery, impersonation) with explicit
          attacker capability disclosures.
        </p>
      </header>

      <div className="grid-sidebar">
        <form className="panel" onSubmit={handleRun} aria-labelledby="attack-config-heading">
          <div className="panel-header">
            <h3 id="attack-config-heading" className="panel-title">
              Adversarial Configuration
            </h3>
            <StatusBadge kind="warn" label={`[${attackKind.toUpperCase()}]`} />
          </div>

          <div className="form-group">
            <label htmlFor="as-kind" className="form-label">
              Attack Scenario
            </label>
            <select
              id="as-kind"
              className="select"
              value={attackKind}
              onChange={(e) => setAttackKind(e.target.value as AttackKind)}
            >
              <option value="replay">Replay</option>
              <option value="forgery">Forgery</option>
              <option value="impersonation">Impersonation</option>
            </select>
          </div>

          {attackKind === 'replay' && (
            <div className="form-group">
              <label htmlFor="as-replay-msg" className="form-label">
                Intercepted Message (m)
              </label>
              <select
                id="as-replay-msg"
                className="select mono"
                value={interceptedMessage}
                onChange={(e) => setInterceptedMessage(e.target.value as '0' | '1')}
              >
                <option value="0">0</option>
                <option value="1">1</option>
              </select>
              <label className="checkbox-row" style={{ marginTop: '10px' }}>
                <input
                  type="checkbox"
                  checked={bindSessionId}
                  onChange={(e) => setBindSessionId(e.target.checked)}
                />
                <span>
                  Enforce <span className="mono">bind_session_id</span> freshness
                </span>
              </label>
            </div>
          )}

          {attackKind === 'forgery' && (
            <div>
              <div className="grid-2">
                <div className="form-group">
                  <label htmlFor="as-forgery-msg" className="form-label">
                    Forged Message m′
                  </label>
                  <select
                    id="as-forgery-msg"
                    className="select mono"
                    value={forgedMessage}
                    onChange={(e) => setForgedMessage(e.target.value as '0' | '1')}
                  >
                    <option value="1">1</option>
                    <option value="0">0</option>
                  </select>
                </div>
                <div className="form-group">
                  <label htmlFor="as-forgery-strategy" className="form-label">
                    Strategy
                  </label>
                  <select
                    id="as-forgery-strategy"
                    className="select"
                    value={forgeryStrategy}
                    onChange={(e) =>
                      setForgeryStrategy(e.target.value as 'random_guess' | 'partial_knowledge')
                    }
                  >
                    <option value="random_guess">Random guess</option>
                    <option value="partial_knowledge">Partial key knowledge</option>
                  </select>
                </div>
              </div>

              {forgeryStrategy === 'partial_knowledge' && (
                <div className="form-group">
                  <label htmlFor="as-known-frac" className="form-label">
                    known_fraction (0.0 – 1.0)
                  </label>
                  <input
                    id="as-known-frac"
                    type="number"
                    min={0}
                    max={1}
                    step={0.05}
                    className="input input--mono"
                    value={knownFraction}
                    onChange={(e) => setKnownFraction(e.target.value)}
                  />
                </div>
              )}
            </div>
          )}

          {attackKind === 'impersonation' && (
            <div>
              <div className="form-group">
                <label htmlFor="as-imp-strategy" className="form-label">
                  Impersonation Strategy
                </label>
                <select
                  id="as-imp-strategy"
                  className="select"
                  value={impersonationStrategy}
                  onChange={(e) =>
                    setImpersonationStrategy(
                      e.target.value as 'random_states' | 'basis_guessing',
                    )
                  }
                >
                  <option value="random_states">Random BB84 states</option>
                  <option value="basis_guessing">Basis-guessing states</option>
                </select>
              </div>
              <label className="checkbox-row" style={{ marginBottom: '12px' }}>
                <input
                  type="checkbox"
                  checked={spoofChannel}
                  onChange={(e) => setSpoofChannel(e.target.checked)}
                />
                <span>Assume classical channel authentication compromised</span>
              </label>
            </div>
          )}

          <div className="grid-2">
            <div className="form-group">
              <label htmlFor="as-seq-len" className="form-label">
                sequence_length (L)
              </label>
              <input
                id="as-seq-len"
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
              <label htmlFor="as-noise" className="form-label">
                channel_noise (0.0 – 0.5)
              </label>
              <input
                id="as-noise"
                type="number"
                min={0}
                max={0.5}
                step={0.01}
                className="input input--mono"
                value={channelNoise}
                onChange={(e) => setChannelNoise(e.target.value)}
              />
            </div>
          </div>

          <div className="grid-2">
            <div className="form-group">
              <label htmlFor="as-sa" className="form-label">
                s_a
              </label>
              <input
                id="as-sa"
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
              <label htmlFor="as-sv" className="form-label">
                s_v
              </label>
              <input
                id="as-sv"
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
              <label htmlFor="as-trials" className="form-label">
                Trials (N)
              </label>
              <input
                id="as-trials"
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
              <label htmlFor="as-seed" className="form-label">
                Explicit RNG Seed
              </label>
              <input
                id="as-seed"
                type="number"
                min={0}
                step={1}
                className="input input--mono"
                value={seed}
                onChange={(e) => setSeed(e.target.value)}
              />
            </div>
          </div>

          {!isValid && (
            <div className="state-notice state-notice--error" role="alert">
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
              {loading ? 'Running Attack…' : `Run ${doc.title}`}
            </button>
          </div>
        </form>

        <div>
          <section className="panel" aria-labelledby="attack-disclosure-heading">
            <div className="panel-header">
              <h3 id="attack-disclosure-heading" className="panel-title">
                Attacker Capabilities &amp; Information Disclosure — {doc.title}
              </h3>
              <StatusBadge kind="info" label="[MODEL BOUNDARY]" />
            </div>

            <div className="grid-2">
              <div>
                <h4 style={{ fontSize: '12px', textTransform: 'uppercase', margin: '0 0 6px' }}>
                  Attacker Capabilities
                </h4>
                <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '13px' }}>
                  {doc.capabilities.map((c) => (
                    <li key={c}>{c}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h4 style={{ fontSize: '12px', textTransform: 'uppercase', margin: '0 0 6px' }}>
                  Information Available
                </h4>
                <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '13px' }}>
                  {doc.informationAvailable.map((info) => (
                    <li key={info}>{info}</li>
                  ))}
                </ul>
              </div>
            </div>
            <p style={{ margin: '12px 0 0', fontSize: '12px', color: 'var(--text-secondary)' }}>
              <strong>Not modelled:</strong> {doc.notModelled}
            </p>
          </section>

          <section className="panel" aria-labelledby="attack-output-heading">
            <div className="panel-header">
              <h3 id="attack-output-heading" className="panel-title">
                Attack Simulation Outcome
              </h3>
              {result && (
                <button type="button" className="btn btn--sm" onClick={onOpenResults}>
                  Open in Results
                </button>
              )}
            </div>

            {loading && (
              <StateNotice variant="loading" title={`Running ${doc.title}`}>
                Executing {trials} adversarial trials with seed <span className="mono">{seed}</span>…
              </StateNotice>
            )}

            {error && (
              <StateNotice variant="error" title="Attack simulation failed">
                {error}
              </StateNotice>
            )}

            {!loading && !error && !result && (
              <StateNotice variant="empty" title="No attack simulation run yet">
                Configure attacker parameters and click <strong>Run {doc.title}</strong>.
              </StateNotice>
            )}

            {!loading && !error && result && (
              <div className="metric-grid" style={{ marginBottom: 0 }}>
                <div className="metric-card">
                  <div className="metric-label">Attack Acceptance Rate</div>
                  <div className="metric-value" style={{ fontSize: '15px' }}>
                    {formatRate(result.empirical_success_rate)}
                  </div>
                  <div className="metric-sub">
                    95% CI [{result.confidence_interval.lower.toFixed(4)},{' '}
                    {result.confidence_interval.upper.toFixed(4)}]
                  </div>
                </div>
                <div className="metric-card">
                  <div className="metric-label">Analytical Probability</div>
                  <div className="metric-value" style={{ fontSize: '15px' }}>
                    {result.analytical_probability !== null
                      ? formatRate(result.analytical_probability)
                      : 'N/A (not populated)'}
                  </div>
                  <div className="metric-sub">Separate from empirical rate</div>
                </div>
                <div className="metric-card">
                  <div className="metric-label">Runtime</div>
                  <div className="metric-value" style={{ fontSize: '15px' }}>
                    {result.runtime_ms.toFixed(2)} ms
                  </div>
                  <div className="metric-sub">
                    seed {result.seed} · {result.trials} trials
                  </div>
                </div>
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
