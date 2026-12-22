import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import { DEMO_DATA_LABEL } from '../data/demoFixtures';

describe('App navigation, demo fixtures, and comparison view', () => {
  beforeEach(() => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok', version: '0.1.0' }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );
  });

  it('supports keyboard tab navigation with ArrowRight, ArrowLeft, End, and Home', async () => {
    const user = userEvent.setup();
    render(<App />);

    const overviewTab = screen.getByRole('tab', { name: 'Overview' });
    const stateLabTab = screen.getByRole('tab', { name: 'State Lab' });
    const methodologyTab = screen.getByRole('tab', { name: 'Methodology' });

    overviewTab.focus();
    expect(overviewTab).toHaveAttribute('aria-selected', 'true');

    await user.keyboard('{ArrowRight}');
    expect(stateLabTab).toHaveAttribute('aria-selected', 'true');
    expect(stateLabTab).toHaveFocus();

    await user.keyboard('{End}');
    expect(methodologyTab).toHaveAttribute('aria-selected', 'true');
    expect(methodologyTab).toHaveFocus();

    await user.keyboard('{Home}');
    expect(overviewTab).toHaveAttribute('aria-selected', 'true');

    await user.keyboard('{ArrowLeft}');
    expect(methodologyTab).toHaveAttribute('aria-selected', 'true');
  });

  it('loads offline demo fixtures with explicit disclaimer and renders comparison & SVG charts', async () => {
    const user = userEvent.setup();
    render(<App />);

    const loadDemoBtn = await screen.findByRole('button', {
      name: /Load Offline Demo Fixtures/i,
    });
    await user.click(loadDemoBtn);

    expect(screen.getByRole('heading', { name: /Results & Exports/i })).toBeInTheDocument();
    expect(screen.getAllByText(new RegExp(DEMO_DATA_LABEL, 'i')).length).toBeGreaterThan(0);

    // Mismatch distribution SVG chart with axis labels
    expect(screen.getByText(/Mismatch count \(positions\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Trials \(count\)/i)).toBeInTheDocument();

    // Side-by-side comparison section & SVG chart
    expect(
      screen.getByRole('heading', { name: /Side-by-Side Experiment Comparison/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Empirical acceptance rate \(%\) with 95% Wilson CI whiskers/i),
    ).toBeInTheDocument();
    expect(screen.getByLabelText(/Experiment A/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Experiment B/i)).toBeInTheDocument();
  });
});
