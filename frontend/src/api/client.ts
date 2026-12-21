import type {
  ApiErrorPayload,
  ComplexNumber,
  ExperimentRequest,
  ExperimentResult,
  HealthResponse,
  ProtocolProfileDetail,
  ProtocolProfileSummary,
  StateInspectRequest,
  StateInspectResponse,
  StateMeasureRequest,
  StateMeasureResponse,
} from './types';

const API_BASE = '/api/v1';

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details?: Record<string, unknown>;

  constructor(
    message: string,
    status: number,
    code = 'UNKNOWN_ERROR',
    details?: Record<string, unknown>,
  ) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        ...(init?.headers ?? {}),
      },
    });
  } catch (err) {
    const detail = err instanceof Error ? err.message : 'Network request failed';
    throw new ApiError(
      `Unable to reach simulator backend (${detail}). Verify the API server is running.`,
      0,
      'NETWORK_ERROR',
    );
  }

  if (!response.ok) {
    let parsed: ApiErrorPayload | null = null;
    try {
      parsed = (await response.json()) as ApiErrorPayload;
    } catch {
      // Ignore JSON parse failure on error body
    }
    if (parsed?.error) {
      throw new ApiError(
        parsed.error.message,
        response.status,
        parsed.error.code,
        parsed.error.details,
      );
    }
    throw new ApiError(
      `Request failed with HTTP ${response.status} ${response.statusText}`,
      response.status,
      'HTTP_ERROR',
    );
  }

  return (await response.json()) as T;
}

export function getHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/health');
}

export function listProtocols(): Promise<ProtocolProfileSummary[]> {
  return requestJson<ProtocolProfileSummary[]>(`${API_BASE}/protocols`);
}

export function getProtocol(profileId: string): Promise<ProtocolProfileDetail> {
  return requestJson<ProtocolProfileDetail>(
    `${API_BASE}/protocols/${encodeURIComponent(profileId)}`,
  );
}

export function inspectState(req: StateInspectRequest): Promise<StateInspectResponse> {
  return requestJson<StateInspectResponse>(`${API_BASE}/state/inspect`, {
    method: 'POST',
    body: JSON.stringify(req),
  });
}

export function measureState(req: StateMeasureRequest): Promise<StateMeasureResponse> {
  return requestJson<StateMeasureResponse>(`${API_BASE}/state/measure`, {
    method: 'POST',
    body: JSON.stringify(req),
  });
}

export function runExperiment(req: ExperimentRequest): Promise<ExperimentResult> {
  return requestJson<ExperimentResult>(`${API_BASE}/experiments`, {
    method: 'POST',
    body: JSON.stringify(req),
  });
}

export function getExperiment(experimentId: string): Promise<ExperimentResult> {
  return requestJson<ExperimentResult>(
    `${API_BASE}/experiments/${encodeURIComponent(experimentId)}`,
  );
}

export function getExportUrl(experimentId: string, format: 'json' | 'csv'): string {
  return `${API_BASE}/experiments/${encodeURIComponent(experimentId)}/export?format=${format}`;
}

export function formatComplex(value: ComplexNumber, digits = 4): string {
  const re = Math.abs(value.real) < 1e-12 ? 0 : value.real;
  const im = Math.abs(value.imag) < 1e-12 ? 0 : value.imag;
  const reStr = re.toFixed(digits);
  const imAbsStr = Math.abs(im).toFixed(digits);
  if (im === 0) return reStr;
  const sign = im >= 0 ? '+' : '-';
  return `${reStr} ${sign} ${imAbsStr}i`;
}

export function formatRate(rate: number): string {
  return `${(rate * 100).toFixed(2)}% (${rate.toFixed(4)})`;
}

export function buildCsvFromResult(result: ExperimentResult): string {
  const rows: [string, string][] = [
    ['experiment_id', result.experiment_id],
    ['created_at', result.created_at],
    ['simulator_version', result.simulator_version],
    ['protocol_profile_id', result.protocol_profile_id],
    ['scenario', result.scenario],
    ['seed', String(result.seed)],
    ['trials', String(result.trials)],
    ['empirical_success_rate', String(result.empirical_success_rate)],
    [
      'confidence_interval',
      `${result.confidence_interval.method} (${result.confidence_interval.confidence_level}): [${result.confidence_interval.lower}, ${result.confidence_interval.upper}]`,
    ],
    [
      'analytical_probability',
      result.analytical_probability === null ? 'null' : String(result.analytical_probability),
    ],
    [
      'security_bound',
      result.security_bound === null ? 'null' : String(result.security_bound),
    ],
    ['runtime_ms', String(result.runtime_ms)],
    ['complexity_notes', result.complexity_notes],
    ['assumptions', result.assumptions.join(' | ')],
    ['limitations', result.limitations.join(' | ')],
  ];

  const escapeCsv = (cell: string) => `"${cell.replace(/"/g, '""')}"`;
  return ['field,value', ...rows.map(([k, v]) => `${escapeCsv(k)},${escapeCsv(v)}`)].join('\n');
}
