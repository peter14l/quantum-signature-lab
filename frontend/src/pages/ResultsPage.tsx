import { useState } from 'react';
import { buildCsvFromResult, formatRate, getExportUrl } from '../api/client';
import type { ExperimentResult, MismatchBin, TabId } from '../api/types';
import { StateNotice, StatusBadge } from '../components/NoticeBanner';

interface ResultsPageProps {
  latestExperiment: ExperimentResult | null;
  history: ExperimentResult[];
  onSelectExperiment: (exp: ExperimentResult) => void;
  onNavigate: (tab: TabId) => void;
}

function normalizeMismatchBins(
  dist: ExperimentResult['mismatch_distribution'],
): MismatchBin[] {
  if (!dist) return [];
  if (Array.isArray(dist)) return dist;
  return Object.entries(dist).map(([label, count]) => ({ label, count }));
}

export function ResultsPage({
  latestExperiment,
  history,
  onSelectExperiment,
  onNavigate,
}: ResultsPageProps) {
  const [copiedConfig, setCopiedConfig] = useState(false);

  if (!latestExperiment) {
    return (
      <div>
        <header className="page-header">
          <h2>Results &amp; Exports</h2>
          <p>
            Inspect empirical rates, Wilson 95% confidence intervals, mismatch distributions, and
            reproducible experiment metadata.
          </p>
        </header>
        <StateNotice variant="empty" title="No experiment results available">
          <p style={{ margin: '4px 0 12px' }}>
            Run an honest simulation in <strong>Protocol Workbench</strong> or an adversarial run
            in <strong>Attack Studio</strong> to inspect metrics and export JSON/CSV records.
          </p>
          <div className="btn-row">
            <button type="button" className="btn btn--sm" onClick={() => onNavigate('protocol')}>
              Go to Protocol Workbench
            </button>
            <button type="button" className="btn btn--sm" onClick={() => onNavigate('attack')}>
              Go to Attack Studio
            </button>
          </div>
        </StateNotice>
      </div>
    );
  }

  const exp = latestExperiment;
  const acceptanceRate = exp.empirical_success_rate;
  const rejectionRate = exp.rejection_rate ?? 1 - acceptanceRate;
  const bins = normalizeMismatchBins(exp.mismatch_distribution);
  const maxBinCount = Math.max(1, ...bins.map((b) => b.count));

  function handleCopyConfig() {
    const configPayload = {
      protocol_profile_id: exp.protocol_profile_id,
      scenario: exp.scenario,
      parameters: exp.parameters ?? {},
      trials: exp.trials,
      seed: exp.seed,
      attacker: exp.attacker ?? null,
    };
    void navigator.clipboard?.writeText(JSON.stringify(configPayload, null, 2)).then(() => {
      setCopiedConfig(true);
      setTimeout(() => setCopiedConfig(false), 1800);
    });
  }

  function handleLocalDownload(format: 'json' | 'csv') {
    const content =
      format === 'json' ? JSON.stringify(exp, null, 2) : buildCsvFromResult(exp);
    const mime = format === 'json' ? 'application/json' : 'text/csv;charset=utf-8';
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${exp.experiment_id}.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div>
      <header className="page-header">
        <h2>Results &amp; Exports</h2>
        <p>
          Empirical trial outcomes, confidence intervals, and runtime metadata. Empirical
          simulation rates are not formal security proofs.
        </p>
      </header>

      {history.length > 1 && (
        <section className="panel" style={{ padding: '12px 16px' }}>
          <div className="btn-row">
            <label htmlFor="res-history-select" className="form-label" style={{ margin: 0 }}>
              Session History ({history.length}):
            </label>
            <select
              id="res-history-select"
              className="select mono"
              style={{ width: 'auto', minWidth: '280px' }}
              value={exp.experiment_id}
              onChange={(e) => {
                const found = history.find((item) => item.experiment_id === e.target.value);
                if (found) onSelectExperiment(found);
              }}
            >
              {history.map((item) => (
                <option key={item.experiment_id} value={item.experiment_id}>
                  {item.experiment_id} · {item.scenario} · seed={item.seed} (N={item.trials})
                </option>
              ))}
            </select>
          </div>
        </section>
      )}

      <section className="panel" aria-labelledby="res-meta-heading">
        <div className="panel-header">
          <h3 id="res-meta-heading" className="panel-title">
            Experiment Metadata &amp; Reproducibility
          </h3>
          <div className="btn-row">
            <button type="button" className="btn btn--sm" onClick={handleCopyConfig}>
              {copiedConfig ? 'Copied Config' : 'Copy Config'}
            </button>
            <a
              className="btn btn--sm"
              href={getExportUrl(exp.experiment_id, 'json')}
              download={`${exp.experiment_id}.json`}
            >
              API Export JSON
            </a>
            <a
              className="btn btn--sm"
              href={getExportUrl(exp.experiment_id, 'csv')}
              download={`${exp.experiment_id}.csv`}
            >
              API Export CSV
            </a>
            <button
              type="button"
              className="btn btn--sm"
              onClick={() => handleLocalDownload('json')}
            >
              Download JSON
            </button>
            <button
              type="button"
              className="btn btn--sm"
              onClick={() => handleLocalDownload('csv')}
            >
              Download CSV
            </button>
          </div>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <tbody>
              <tr>
                <th>Experiment ID</th>
                <td className="mono">{exp.experiment_id}</td>
                <th>Protocol Profile</th>
                <td className="mono">{exp.protocol_profile_id}</td>
              </tr>
              <tr>
                <th>Scenario</th>
                <td>
                  <StatusBadge kind={exp.scenario === 'honest' ? 'pass' : 'warn'} label={`[${exp.scenario.toUpperCase()}]`} />
                </td>
                <th>Timestamp</th>
                <td className="mono">{exp.created_at}</td>
              </tr>
              <tr>
                <th>Explicit Seed</th>
                <td className="mono">{exp.seed}</td>
                <th>Trials (N)</th>
                <td className="mono">{exp.trials}</td>
              </tr>
              <tr>
                <th>Simulator Version</th>
                <td className="mono">{exp.simulator_version}</td>
                <th>Wall-Clock Runtime</th>
                <td className="mono">{exp.runtime_ms.toFixed(2)} ms</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel" aria-labelledby="res-metrics-heading">
        <div className="panel-header">
          <h3 id="res-metrics-heading" className="panel-title">
            Empirical vs. Analytical Quantities
          </h3>
          <StatusBadge kind="info" label="[SEPARATED METRICS]" />
        </div>

        <div className="metric-grid">
          <div className="metric-card">
            <div className="metric-label">Empirical Acceptance Rate</div>
            <div className="metric-value" style={{ fontSize: '16px' }}>
              {formatRate(acceptanceRate)}
            </div>
            <div className="metric-sub">
              {exp.accepted_count !== undefined
                ? `${exp.accepted_count} / ${exp.trials} accepted`
                : `k / N over ${exp.trials} trials`}
            </div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Empirical Rejection Rate</div>
            <div className="metric-value" style={{ fontSize: '16px' }}>
              {formatRate(rejectionRate)}
            </div>
            <div className="metric-sub">
              {exp.rejected_count !== undefined
                ? `${exp.rejected_count} / ${exp.trials} rejected`
                : '1 − acceptance rate'}
            </div>
          </div>

          <div className="metric-card">
            <div className="metric-label">
              {exp.confidence_interval.method} {(exp.confidence_interval.confidence_level * 100).toFixed(0)}% CI
            </div>
            <div className="metric-value" style={{ fontSize: '15px' }}>
              [{exp.confidence_interval.lower.toFixed(4)}, {exp.confidence_interval.upper.toFixed(4)}]
            </div>
            <div className="metric-sub">Binomial interval on empirical rate</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Analytical Probability (Model)</div>
            <div className="metric-value" style={{ fontSize: '15px' }}>
              {exp.analytical_probability !== null
                ? formatRate(exp.analytical_probability)
                : 'Not populated'}
            </div>
            <div className="metric-sub">
              {exp.analytical_probability !== null
                ? 'Closed-form model derivation'
                : 'No closed-form derivation attached'}
            </div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Formal Security Bound</div>
            <div className="metric-value" style={{ fontSize: '15px' }}>
              {exp.security_bound !== null ? exp.security_bound.toExponential(3) : 'Not computed'}
            </div>
            <div className="metric-sub">
              Empirical simulation is not a formal proof
            </div>
          </div>
        </div>

        <div className="form-group" style={{ marginBottom: 0 }}>
          <span className="form-label">Complexity &amp; Resource Notes</span>
          <div className="matrix-box">{exp.complexity_notes}</div>
        </div>
      </section>

      <section className="panel" aria-labelledby="res-mismatch-heading">
        <div className="panel-header">
          <h3 id="res-mismatch-heading" className="panel-title">
            Mismatch Distribution
          </h3>
        </div>
        {bins.length === 0 ? (
          <StateNotice variant="empty" title="No mismatch histogram data">
            This experiment record did not include per-bin mismatch counts.
          </StateNotice>
        ) : (
          <div className="bar-list">
            {bins.map((bin) => {
              const widthPct = Math.round((bin.count / maxBinCount) * 100);
              return (
                <div key={bin.label} className="bar-row">
                  <span>{bin.label}</span>
                  <div className="bar-track" aria-hidden="true">
                    <div className="bar-fill" style={{ width: `${widthPct}%` }} />
                  </div>
                  <span style={{ textAlign: 'right' }}>{bin.count}</span>
                </div>
              );
            })}
          </div>
        )}
      </section>

      <div className="grid-2">
        <section className="panel" aria-labelledby="res-assumptions-heading">
          <div className="panel-header">
            <h3 id="res-assumptions-heading" className="panel-title">
              Declared Assumptions
            </h3>
          </div>
          <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '13px' }}>
            {exp.assumptions.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </section>

        <section className="panel" aria-labelledby="res-limitations-heading">
          <div className="panel-header">
            <h3 id="res-limitations-heading" className="panel-title">
              Declared Limitations
            </h3>
          </div>
          <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '13px' }}>
            {exp.limitations.map((l) => (
              <li key={l}>{l}</li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
