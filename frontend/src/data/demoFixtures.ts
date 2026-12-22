import type { ExperimentResult } from '../api/types';

export const DEMO_DATA_LABEL = 'Demo data — not a simulation result';

export function isDemoExperiment(exp: ExperimentResult): boolean {
  return exp.experiment_id.startsWith('demo-');
}

export const DEMO_EXPERIMENTS: ExperimentResult[] = [
  {
    experiment_id: 'demo-honest-wallden-p1',
    created_at: '2026-12-22T00:00:00+00:00',
    simulator_version: '0.1.0-demo',
    protocol_profile_id: 'wallden_p1_educational',
    scenario: 'honest',
    seed: 12345,
    trials: 200,
    assumptions: [
      'Demo fixture only — not produced by a live backend run.',
      'Ideal authenticated classical channels between Alice, Bob, and Charlie.',
      'Single-qubit BB84 states {|0⟩, |1⟩, |+⟩, |−⟩} without optical loss or dark counts.',
    ],
    limitations: [
      'Demo data — not a simulation result.',
      'Empirical Monte Carlo rates are finite-sample estimates, not a formal security proof.',
    ],
    parameters: {
      sequence_length: 32,
      s_a: 0.05,
      s_v: 0.1,
      message: 0,
      channel_noise: 0.0,
      bind_session_id: true,
    },
    attacker: null,
    empirical_success_rate: 1.0,
    accepted_count: 200,
    rejected_count: 0,
    rejection_rate: 0.0,
    confidence_interval: {
      method: 'Wilson',
      confidence_level: 0.95,
      lower: 0.9812,
      upper: 1.0,
    },
    analytical_probability: 1.0,
    security_bound: null,
    mismatch_distribution: [
      { label: '0', count: 200, fraction: 1.0 },
      { label: '1', count: 0, fraction: 0.0 },
    ],
    runtime_ms: 42.5,
    peak_memory_bytes: null,
    complexity_notes:
      'Demo fixture representing 200 noiseless honest trials with sequence_length=32.',
    events: [
      {
        step: 1,
        actor: 'alice',
        action: 'prepare_distribution',
        detail: 'sequence_length=32, states=BB84',
        status: 'info',
      },
      {
        step: 2,
        actor: 'bob_charlie',
        action: 'symmetrize_records',
        detail: 'swap_fraction=0.50',
        status: 'info',
      },
      {
        step: 3,
        actor: 'direct_bob',
        action: 'verify_signature',
        detail: 'mismatch_count=0, threshold=0.05, accepted=true',
        status: 'pass',
      },
    ],
  },
  {
    experiment_id: 'demo-forgery-wallden-p1',
    created_at: '2026-12-22T00:05:00+00:00',
    simulator_version: '0.1.0-demo',
    protocol_profile_id: 'wallden_p1_educational',
    scenario: 'forgery',
    seed: 67890,
    trials: 200,
    assumptions: [
      'Demo fixture only — not produced by a live backend run.',
      'Attacker guesses BB84 states independently at random without Alice’s private sequence.',
    ],
    limitations: [
      'Demo data — not a simulation result.',
      'Does not model coherent joint-state attacks across all L qubits simultaneously.',
    ],
    parameters: {
      sequence_length: 32,
      s_a: 0.05,
      s_v: 0.1,
      message: 0,
      channel_noise: 0.0,
      bind_session_id: true,
    },
    attacker: {
      type: 'forgery',
      forged_message: 1,
      known_fraction: 0.0,
      strategy: 'random_guess',
    },
    empirical_success_rate: 0.015,
    accepted_count: 3,
    rejected_count: 197,
    rejection_rate: 0.985,
    confidence_interval: {
      method: 'Wilson',
      confidence_level: 0.95,
      lower: 0.0051,
      upper: 0.0432,
    },
    analytical_probability: 0.0168,
    security_bound: null,
    mismatch_distribution: [
      { label: '3', count: 3, fraction: 0.015 },
      { label: '5', count: 24, fraction: 0.12 },
      { label: '7', count: 61, fraction: 0.305 },
      { label: '9', count: 72, fraction: 0.36 },
      { label: '11', count: 40, fraction: 0.2 },
    ],
    runtime_ms: 48.2,
    peak_memory_bytes: null,
    complexity_notes:
      'Demo fixture representing 200 random-guess forgery trials with sequence_length=32.',
    events: [
      {
        step: 1,
        actor: 'attacker',
        action: 'forge_signature',
        detail: 'strategy=random_guess, forged_message=1',
        status: 'warn',
      },
      {
        step: 2,
        actor: 'forwarded_charlie',
        action: 'verify_signature',
        detail: 'mismatch_count=8, threshold=0.10, accepted=false',
        status: 'fail',
      },
    ],
  },
  {
    experiment_id: 'demo-replay-bound-wallden-p1',
    created_at: '2026-12-22T00:10:00+00:00',
    simulator_version: '0.1.0-demo',
    protocol_profile_id: 'wallden_p1_educational',
    scenario: 'replay',
    seed: 24680,
    trials: 200,
    assumptions: [
      'Demo fixture only — not produced by a live backend run.',
      'Session freshness binding (bind_session_id=true) is enforced by the verifier.',
    ],
    limitations: [
      'Demo data — not a simulation result.',
      'Session ID binding is an explicit educational modelling choice.',
    ],
    parameters: {
      sequence_length: 32,
      s_a: 0.05,
      s_v: 0.1,
      message: 0,
      channel_noise: 0.0,
      bind_session_id: true,
    },
    attacker: {
      type: 'replay',
      target_session_bound: true,
      intercepted_message: 0,
    },
    empirical_success_rate: 0.0,
    accepted_count: 0,
    rejected_count: 200,
    rejection_rate: 1.0,
    confidence_interval: {
      method: 'Wilson',
      confidence_level: 0.95,
      lower: 0.0,
      upper: 0.0188,
    },
    analytical_probability: 0.0,
    security_bound: null,
    mismatch_distribution: [{ label: '0', count: 200, fraction: 1.0 }],
    runtime_ms: 36.1,
    peak_memory_bytes: null,
    complexity_notes:
      'Demo fixture representing 200 replay trials with session_id freshness binding enabled.',
  },
];
