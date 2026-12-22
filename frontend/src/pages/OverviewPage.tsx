import { useEffect, useState } from 'react';
import { formatRate, getHealth } from '../api/client';
import type { ExperimentResult, TabId } from '../api/types';
import { StateNotice, StatusBadge } from '../components/NoticeBanner';
import { DEMO_DATA_LABEL, isDemoExperiment } from '../data/demoFixtures';

interface OverviewPageProps {
  onNavigate: (tab: TabId) => void;
  latestExperiment: ExperimentResult | null;
  onLoadDemoFixtures?: () => void;
}

export function OverviewPage({
  onNavigate,
  latestExperiment,
  onLoadDemoFixtures,
}: OverviewPageProps) {
  const [healthStatus, setHealthStatus] = useState<'checking' | 'online' | 'offline'>('checking');
  const [backendVersion, setBackendVersion] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    getHealth()
      .then((res) => {
        if (!active) return;
        setHealthStatus(res.status === 'ok' || res.status === 'healthy' ? 'online' : 'offline');
        setBackendVersion(res.version ?? null);
      })
      .catch(() => {
        if (!active) return;
        setHealthStatus('offline');
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div>
      <header className="page-header">
        <h2>Overview</h2>
        <p>
          Reproducible quantum-state and Quantum Digital Signature (QDS) simulation workbench.
        </p>
      </header>

      <div className="grid-2">
        <section className="panel" aria-labelledby="overview-purpose-heading">
          <div className="panel-header">
            <h3 id="overview-purpose-heading" className="panel-title">
              Project Purpose &amp; Scope
            </h3>
            {healthStatus === 'checking' && <StatusBadge kind="info" label="[CHECKING API]" />}
            {healthStatus === 'online' && (
              <StatusBadge
                kind="pass"
                label={backendVersion ? `[API ONLINE · ${backendVersion}]` : '[API ONLINE]'}
              />
            )}
            {healthStatus === 'offline' && <StatusBadge kind="warn" label="[API OFFLINE]" />}
          </div>
          <p style={{ marginTop: 0 }}>
            Quantum Signature Lab provides an interactive environment to inspect single-qubit
            quantum states, Pauli/Hadamard operators, and projective measurements, and to run
            deterministic, seed-controlled Monte Carlo simulations of documented QDS protocols.
          </p>
          <p style={{ marginBottom: 0 }}>
            All experiments require an explicit RNG seed, protocol profile, trial count, and
            attacker capability specification so every run can be reproduced and audited.
          </p>
        </section>

        <section className="panel" aria-labelledby="overview-profile-heading">
          <div className="panel-header">
            <h3 id="overview-profile-heading" className="panel-title">
              Protocol Profile Status
            </h3>
            <StatusBadge kind="pass" label="[APPROVED PROFILE]" />
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Profile ID</th>
                  <th>Basis</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="mono">wallden_p1_educational</td>
                  <td>Wallden et al. (2015), Protocol P1</td>
                  <td>
                    <StatusBadge kind="pass" label="[ACTIVE]" />
                  </td>
                </tr>
                <tr>
                  <td className="mono">amiri_kgp_candidate</td>
                  <td>Amiri et al. (2016), KGP-QDS</td>
                  <td>
                    <StatusBadge kind="info" label="[DEFERRED]" />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>

      <section className="panel" aria-labelledby="overview-limitations-heading">
        <div className="panel-header">
          <h3 id="overview-limitations-heading" className="panel-title">
            Explicit Model Limitations &amp; Idealizations
          </h3>
          <StatusBadge kind="warn" label="[BOUNDARIES]" />
        </div>
        <ul style={{ margin: 0, paddingLeft: '18px' }}>
          <li>
            <strong>No optical hardware effects:</strong> Optical loss, detector dark counts,
            multi-photon coherent-state pulses, and physical multiport imperfections are not
            modelled.
          </li>
          <li>
            <strong>No finite-key composable security bounds:</strong> The simulator reports
            empirical trial rates, Wilson 95% confidence intervals, and documented single-trial
            analytical probabilities where applicable. It does not compute composable security
            parameters <span className="mono">ε</span>.
          </li>
          <li>
            <strong>Ideal authenticated classical channels:</strong> Pairwise classical
            authentication and secret recipient-symmetrization channels are assumed ideal.
          </li>
          <li>
            <strong>Educational small-L regime:</strong> Sequence lengths are bounded for
            interactive state-level simulation and are not cryptographic key lengths.
          </li>
        </ul>
      </section>

      <section className="panel" aria-labelledby="overview-nav-heading">
        <div className="panel-header">
          <h3 id="overview-nav-heading" className="panel-title">
            Quick Navigation
          </h3>
        </div>
        <div className="grid-3">
          <div className="metric-card">
            <div className="metric-label">01 · Quantum Core</div>
            <p style={{ fontSize: '12px', margin: '4px 0 10px' }}>
              Prepare BB84 or Bloch states, apply Pauli/Hadamard gates, and sample projective
              measurements.
            </p>
            <button type="button" className="btn btn--sm" onClick={() => onNavigate('state-lab')}>
              Open State Lab
            </button>
          </div>
          <div className="metric-card">
            <div className="metric-label">02 · Honest Flow</div>
            <p style={{ fontSize: '12px', margin: '4px 0 10px' }}>
              Configure <span className="mono">wallden_p1_educational</span> parameters and inspect
              honest verification events.
            </p>
            <button type="button" className="btn btn--sm" onClick={() => onNavigate('protocol')}>
              Open Protocol Workbench
            </button>
          </div>
          <div className="metric-card">
            <div className="metric-label">03 · Adversarial Scenarios</div>
            <p style={{ fontSize: '12px', margin: '4px 0 10px' }}>
              Run replay, forgery, and impersonation experiments with explicit attacker
              capabilities.
            </p>
            <button type="button" className="btn btn--sm" onClick={() => onNavigate('attack')}>
              Open Attack Studio
            </button>
          </div>
        </div>
      </section>

      <section className="panel" aria-labelledby="overview-recent-heading">
        <div className="panel-header">
          <h3 id="overview-recent-heading" className="panel-title">
            Latest Session Experiment
          </h3>
          {latestExperiment && (
            <button type="button" className="btn btn--sm" onClick={() => onNavigate('results')}>
              View Full Results
            </button>
          )}
        </div>
        {!latestExperiment ? (
          <StateNotice variant="empty" title="No experiments run in this session">
            <p style={{ margin: '4px 0 10px' }}>
              Configure an honest run in <strong>Protocol Workbench</strong> or an adversarial run
              in <strong>Attack Studio</strong>. Nothing is auto-executed on page load.
            </p>
            {onLoadDemoFixtures && (
              <button
                type="button"
                className="btn btn--sm"
                onClick={() => {
                  onLoadDemoFixtures();
                  onNavigate('results');
                }}
              >
                Load Offline Demo Fixtures
              </button>
            )}
          </StateNotice>
        ) : (
          <div>
            {isDemoExperiment(latestExperiment) && (
              <div className="state-notice state-notice--error" style={{ marginBottom: '12px' }}>
                <StatusBadge kind="warn" label="[DEMO FIXTURE]" />{' '}
                <strong>{DEMO_DATA_LABEL}</strong>
              </div>
            )}
            <div className="metric-grid" style={{ marginBottom: 0 }}>
            <div className="metric-card">
              <div className="metric-label">Experiment ID</div>
              <div className="metric-value" style={{ fontSize: '13px' }}>
                {latestExperiment.experiment_id}
              </div>
              <div className="metric-sub">scenario: {latestExperiment.scenario}</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Seed / Trials</div>
              <div className="metric-value" style={{ fontSize: '15px' }}>
                {latestExperiment.seed} / {latestExperiment.trials}
              </div>
              <div className="metric-sub">{latestExperiment.protocol_profile_id}</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Empirical Acceptance</div>
              <div className="metric-value" style={{ fontSize: '15px' }}>
                {formatRate(latestExperiment.empirical_success_rate)}
              </div>
              <div className="metric-sub">
                95% CI [{latestExperiment.confidence_interval.lower.toFixed(4)},{' '}
                {latestExperiment.confidence_interval.upper.toFixed(4)}]
              </div>
            </div>
          </div>
          </div>
        )}
      </section>
    </div>
  );
}
