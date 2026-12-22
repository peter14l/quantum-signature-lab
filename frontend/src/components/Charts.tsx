import type { ExperimentResult, MismatchBin } from '../api/types';

interface MismatchDistributionChartProps {
  bins: MismatchBin[];
  title?: string;
}

export function MismatchDistributionChart({
  bins,
  title = 'Mismatch count distribution across trials',
}: MismatchDistributionChartProps) {
  if (bins.length === 0) return null;

  const width = 560;
  const height = 220;
  const padLeft = 56;
  const padRight = 18;
  const padTop = 18;
  const padBottom = 46;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const maxCount = Math.max(1, ...bins.map((b) => b.count));
  const yTicks = [0, Math.round(maxCount / 2), maxCount];
  const barSlotW = plotW / bins.length;
  const barW = Math.max(8, Math.min(40, barSlotW * 0.68));

  return (
    <div className="chart-container">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="svg-chart"
        role="img"
        aria-label={`${title}. X-axis: Mismatch count (positions). Y-axis: Trials (count).`}
      >
        <title>{title}</title>

        {/* Y-axis gridlines and tick labels */}
        {yTicks.map((tick, idx) => {
          const y = padTop + plotH - (tick / maxCount) * plotH;
          return (
            <g key={`${tick}-${idx}`}>
              <line
                x1={padLeft}
                y1={y}
                x2={padLeft + plotW}
                y2={y}
                stroke="#e2e8f0"
                strokeWidth="1"
              />
              <text
                x={padLeft - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#4b5563"
                fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
              >
                {tick}
              </text>
            </g>
          );
        })}

        {/* Axes */}
        <line
          x1={padLeft}
          y1={padTop}
          x2={padLeft}
          y2={padTop + plotH}
          stroke="#6b7280"
          strokeWidth="1.2"
        />
        <line
          x1={padLeft}
          y1={padTop + plotH}
          x2={padLeft + plotW}
          y2={padTop + plotH}
          stroke="#6b7280"
          strokeWidth="1.2"
        />

        {/* Bars */}
        {bins.map((bin, idx) => {
          const barH = (bin.count / maxCount) * plotH;
          const x = padLeft + idx * barSlotW + (barSlotW - barW) / 2;
          const y = padTop + plotH - barH;
          return (
            <g key={bin.label}>
              <rect
                x={x}
                y={y}
                width={barW}
                height={Math.max(1, barH)}
                fill="#0f4c81"
                rx="2"
              >
                <title>
                  Mismatch {bin.label}: {bin.count} trials
                </title>
              </rect>
              <text
                x={x + barW / 2}
                y={padTop + plotH + 15}
                textAnchor="middle"
                fontSize="11"
                fill="#374151"
                fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
              >
                {bin.label}
              </text>
              {bin.count > 0 && barH > 16 && (
                <text
                  x={x + barW / 2}
                  y={y - 4}
                  textAnchor="middle"
                  fontSize="10"
                  fill="#111827"
                  fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
                >
                  {bin.count}
                </text>
              )}
            </g>
          );
        })}

        {/* Axis Titles */}
        <text
          x={padLeft + plotW / 2}
          y={height - 8}
          textAnchor="middle"
          fontSize="11"
          fontWeight="600"
          fill="#374151"
        >
          Mismatch count (positions)
        </text>
        <text
          x={14}
          y={padTop + plotH / 2}
          textAnchor="middle"
          fontSize="11"
          fontWeight="600"
          fill="#374151"
          transform={`rotate(-90 14 ${padTop + plotH / 2})`}
        >
          Trials (count)
        </text>
      </svg>
    </div>
  );
}

interface ComparisonRatesChartProps {
  expA: ExperimentResult;
  expB: ExperimentResult;
}

export function ComparisonRatesChart({ expA, expB }: ComparisonRatesChartProps) {
  const width = 560;
  const height = 175;
  const padLeft = 150;
  const padRight = 24;
  const padTop = 20;
  const padBottom = 42;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const items = [
    { label: `A: ${expA.scenario} (seed ${expA.seed})`, exp: expA, color: '#0f4c81' },
    { label: `B: ${expB.scenario} (seed ${expB.seed})`, exp: expB, color: '#475569' },
  ];

  const xTicks = [0, 25, 50, 75, 100];
  const rowH = plotH / items.length;

  return (
    <div className="chart-container">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="svg-chart"
        role="img"
        aria-label="Side-by-side empirical acceptance rate comparison with 95% Wilson confidence intervals. X-axis: Acceptance rate (%)."
      >
        <title>Empirical Acceptance Rate &amp; 95% Wilson CI Comparison</title>

        {/* X-axis gridlines */}
        {xTicks.map((pct) => {
          const x = padLeft + (pct / 100) * plotW;
          return (
            <g key={pct}>
              <line
                x1={x}
                y1={padTop}
                x2={x}
                y2={padTop + plotH}
                stroke="#e2e8f0"
                strokeWidth="1"
              />
              <text
                x={x}
                y={padTop + plotH + 15}
                textAnchor="middle"
                fontSize="11"
                fill="#4b5563"
                fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
              >
                {pct}%
              </text>
            </g>
          );
        })}

        {/* Baseline axes */}
        <line
          x1={padLeft}
          y1={padTop}
          x2={padLeft}
          y2={padTop + plotH}
          stroke="#6b7280"
          strokeWidth="1.2"
        />
        <line
          x1={padLeft}
          y1={padTop + plotH}
          x2={padLeft + plotW}
          y2={padTop + plotH}
          stroke="#6b7280"
          strokeWidth="1.2"
        />

        {/* Rows */}
        {items.map((item, idx) => {
          const cy = padTop + idx * rowH + rowH / 2;
          const rateW = item.exp.empirical_success_rate * plotW;
          const ciLowX = padLeft + item.exp.confidence_interval.lower * plotW;
          const ciHighX = padLeft + item.exp.confidence_interval.upper * plotW;

          return (
            <g key={item.label}>
              <text
                x={padLeft - 8}
                y={cy + 4}
                textAnchor="end"
                fontSize="11"
                fontWeight="600"
                fill="#111827"
                fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
              >
                {item.label}
              </text>
              <rect
                x={padLeft}
                y={cy - 10}
                width={Math.max(2, rateW)}
                height={20}
                fill={item.color}
                opacity="0.88"
                rx="2"
              >
                <title>
                  {item.label}: {(item.exp.empirical_success_rate * 100).toFixed(2)}%
                </title>
              </rect>
              {/* 95% Wilson CI whisker */}
              <line
                x1={ciLowX}
                y1={cy}
                x2={ciHighX}
                y2={cy}
                stroke="#111827"
                strokeWidth="1.8"
              />
              <line
                x1={ciLowX}
                y1={cy - 5}
                x2={ciLowX}
                y2={cy + 5}
                stroke="#111827"
                strokeWidth="1.8"
              />
              <line
                x1={ciHighX}
                y1={cy - 5}
                x2={ciHighX}
                y2={cy + 5}
                stroke="#111827"
                strokeWidth="1.8"
              />
            </g>
          );
        })}

        {/* X-axis title */}
        <text
          x={padLeft + plotW / 2}
          y={height - 6}
          textAnchor="middle"
          fontSize="11"
          fontWeight="600"
          fill="#374151"
        >
          Empirical acceptance rate (%) with 95% Wilson CI whiskers
        </text>
      </svg>
    </div>
  );
}
