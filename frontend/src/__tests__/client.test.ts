import { describe, expect, it } from 'vitest';
import { buildCsvFromResult, formatComplex, formatRate } from '../api/client';
import { DEMO_EXPERIMENTS } from '../data/demoFixtures';

describe('API client formatting and CSV export helpers', () => {
  it('formats complex numbers cleanly and suppresses tiny floating-point noise', () => {
    expect(formatComplex({ real: 0.70710678, imag: 0 })).toBe('0.7071');
    expect(formatComplex({ real: 0, imag: -0.5 }, 2)).toBe('0.00 - 0.50i');
    expect(formatComplex({ real: 0.5, imag: 0.5 }, 2)).toBe('0.50 + 0.50i');
    expect(formatComplex({ real: 1e-14, imag: -1e-14 }, 2)).toBe('0.00');
  });

  it('formats empirical rates as percentage and 4-decimal probability', () => {
    expect(formatRate(0.95)).toBe('95.00% (0.9500)');
    expect(formatRate(0)).toBe('0.00% (0.0000)');
  });

  it('builds a quoted CSV summary with required metadata and null fields', () => {
    const sample = DEMO_EXPERIMENTS[0];
    const csv = buildCsvFromResult(sample);
    const lines = csv.split('\n');

    expect(lines[0]).toBe('field,value');
    expect(csv).toContain(`"experiment_id","${sample.experiment_id}"`);
    expect(csv).toContain(`"protocol_profile_id","${sample.protocol_profile_id}"`);
    expect(csv).toContain(`"seed","${sample.seed}"`);
    expect(csv).toContain(`"trials","${sample.trials}"`);
    expect(csv).toContain('"security_bound","null"');
    expect(csv).toContain('"analytical_probability","1"');
  });
});
