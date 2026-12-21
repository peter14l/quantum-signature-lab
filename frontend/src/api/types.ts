export type TabId =
  | 'overview'
  | 'state-lab'
  | 'protocol'
  | 'attack'
  | 'results'
  | 'methodology';

export interface ApiErrorPayload {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
  };
}

export interface HealthResponse {
  status: string;
  version?: string;
}

export interface ProtocolProfileSummary {
  profile_id: string;
  name: string;
  status: string;
  citation?: string;
  summary: string;
}

export interface ProtocolProfileDetail extends ProtocolProfileSummary {
  roles: string[];
  default_parameters: Record<string, unknown>;
  assumptions: string[];
  limitations: string[];
}

export type StatePreset = '|0>' | '|1>' | '|+>' | '|->' | 'custom';
export type PauliGate = 'I' | 'X' | 'Y' | 'Z' | 'H';
export type MeasurementBasis = 'Z' | 'X' | 'Y';

export interface ComplexNumber {
  real: number;
  imag: number;
}

export interface StateInspectRequest {
  preset?: Exclude<StatePreset, 'custom'>;
  theta?: number;
  phi?: number;
  gates: PauliGate[];
}

export interface StateInspectResponse {
  num_qubits: number;
  dimension: number;
  state_vector: ComplexNumber[];
  density_matrix: ComplexNumber[][];
  norm: number;
  trace: number;
  purity: number;
  memory_bytes?: {
    statevector: number;
    density_matrix: number;
  };
}

export interface StateMeasureRequest {
  preset?: Exclude<StatePreset, 'custom'>;
  theta?: number;
  phi?: number;
  gates: PauliGate[];
  basis: MeasurementBasis;
  shots: number;
  seed: number;
}

export interface StateMeasureResponse {
  basis: MeasurementBasis;
  shots: number;
  seed: number;
  counts: Record<string, number>;
  probabilities: Record<string, number>;
  empirical_frequencies: Record<string, number>;
}

export type ScenarioType = 'honest' | 'replay' | 'forgery' | 'impersonation';

export interface WalldenP1Parameters {
  sequence_length: number;
  s_a: number;
  s_v: number;
  message: 0 | 1;
  channel_noise: number;
  bind_session_id: boolean;
}

export type AttackerConfig =
  | {
      type: 'replay';
      target_session_bound: boolean;
      intercepted_message: 0 | 1;
    }
  | {
      type: 'forgery';
      forged_message: 0 | 1;
      known_fraction: number;
      strategy: 'random_guess' | 'partial_knowledge';
    }
  | {
      type: 'impersonation';
      target_role: 'alice';
      spoof_authenticated_channel: boolean;
      strategy: 'random_states' | 'basis_guessing';
    };

export interface ExperimentRequest {
  protocol_profile_id: string;
  scenario: ScenarioType;
  parameters: WalldenP1Parameters;
  trials: number;
  seed: number;
  attacker: AttackerConfig | null;
}

export interface ConfidenceInterval {
  method: string;
  confidence_level: number;
  lower: number;
  upper: number;
}

export interface ProtocolEvent {
  step: number;
  actor: string;
  action: string;
  detail: string;
  status?: 'pass' | 'fail' | 'warn' | 'info';
}

export interface MismatchBin {
  label: string;
  count: number;
  fraction?: number;
}

export interface ExperimentResult {
  experiment_id: string;
  created_at: string;
  simulator_version: string;
  protocol_profile_id: string;
  scenario: ScenarioType;
  seed: number;
  trials: number;
  assumptions: string[];
  limitations: string[];
  parameters?: Record<string, unknown>;
  attacker?: Record<string, unknown> | null;
  empirical_success_rate: number;
  accepted_count?: number;
  rejected_count?: number;
  rejection_rate?: number;
  confidence_interval: ConfidenceInterval;
  analytical_probability: number | null;
  security_bound: number | null;
  mismatch_distribution?: MismatchBin[] | Record<string, number>;
  runtime_ms: number;
  peak_memory_bytes?: number | null;
  complexity_notes: string;
  events?: ProtocolEvent[];
}
