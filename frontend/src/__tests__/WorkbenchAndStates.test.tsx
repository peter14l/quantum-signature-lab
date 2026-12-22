import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { DEMO_EXPERIMENTS } from '../data/demoFixtures';
import { ProtocolWorkbenchPage } from '../pages/ProtocolWorkbenchPage';
import { StateLabPage } from '../pages/StateLabPage';

describe('ProtocolWorkbenchPage validation and request lifecycle', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('validates 0 < s_a < s_v < 0.5 and sequence_length bounds before submission', async () => {
    const user = userEvent.setup();
    render(
      <ProtocolWorkbenchPage onExperimentComplete={vi.fn()} onOpenResults={vi.fn()} />,
    );

    const saInput = screen.getByLabelText(/Direct threshold s_a/i);
    const svInput = screen.getByLabelText(/Forward threshold s_v/i);
    const seqInput = screen.getByLabelText(/sequence_length/i);
    const submitBtn = screen.getByRole('button', { name: /Run Honest Simulation/i });

    expect(submitBtn).toBeEnabled();

    await user.clear(saInput);
    await user.type(saInput, '0.30');
    await user.clear(svInput);
    await user.type(svInput, '0.20');

    expect(screen.getByText(/Thresholds must satisfy 0 < s_a < s_v < 0\.5/i)).toBeInTheDocument();
    expect(submitBtn).toBeDisabled();

    await user.clear(saInput);
    await user.type(saInput, '0.10');
    await user.clear(seqInput);
    await user.type(seqInput, '15');

    expect(
      screen.getByText(/sequence_length must be an even integer in \[4, 512\]/i),
    ).toBeInTheDocument();
    expect(submitBtn).toBeDisabled();
  });

  it('renders loading, result, and error states from API responses', async () => {
    const user = userEvent.setup();
    const onComplete = vi.fn();

    let resolveFetch: (res: Response) => void = () => {};
    const pendingFetch = new Promise<Response>((resolve) => {
      resolveFetch = resolve;
    });

    vi.spyOn(globalThis, 'fetch').mockReturnValueOnce(pendingFetch);

    render(
      <ProtocolWorkbenchPage onExperimentComplete={onComplete} onOpenResults={vi.fn()} />,
    );

    await user.click(screen.getByRole('button', { name: /Run Honest Simulation/i }));
    expect(screen.getByText(/Executing honest QDS simulation/i)).toBeInTheDocument();

    const mockResult = {
      ...DEMO_EXPERIMENTS[0],
      experiment_id: 'exp-live123',
      simulator_version: '0.1.0',
    };
    resolveFetch(
      new Response(JSON.stringify(mockResult), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    await waitFor(() => {
      expect(onComplete).toHaveBeenCalledWith(mockResult);
    });
    expect(screen.getByText(/Honest Acceptance/i)).toBeInTheDocument();
    expect(screen.getByText(/prepare_distribution/i)).toBeInTheDocument();

    // Error state on 422 response
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: {
            code: 'REQUEST_VALIDATION_ERROR',
            message: 'Invalid parameters.',
            details: {},
          },
        }),
        { status: 422, headers: { 'Content-Type': 'application/json' } },
      ),
    );

    await user.click(screen.getByRole('button', { name: /Run Honest Simulation/i }));
    await waitFor(() => {
      expect(screen.getByText(/REQUEST_VALIDATION_ERROR: Invalid parameters\./i)).toBeInTheDocument();
    });
  });
});

describe('StateLabPage empty and validation states', () => {
  it('shows empty states on load and validates custom Bloch angles', async () => {
    const user = userEvent.setup();
    render(<StateLabPage />);

    expect(screen.getByText(/No state inspected yet/i)).toBeInTheDocument();
    expect(screen.getByText(/No measurement samples yet/i)).toBeInTheDocument();

    const presetSelect = screen.getByLabelText(/Initial State Preset/i);
    await user.selectOptions(presetSelect, 'custom');

    const thetaInput = screen.getByLabelText(/Polar angle θ/i);
    await user.clear(thetaInput);
    await user.type(thetaInput, '-1');

    expect(screen.getByText(/θ and φ must be finite numbers in \[0, 2π\]/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Inspect State/i })).toBeDisabled();
  });
});
