import { useState } from "react";

import { formatNumber } from "@/lib/format";

type ChartPoint = {
  label: string;
  value: number;
};

type LineChartProps = {
  /** Descrição lida por leitores de tela. */
  label: string;
  data: ChartPoint[];
  stroke?: string;
  axisLabelFormatter?: (label: string, index: number) => string;
  maxAxisLabels?: number;
};

type BarChartProps = {
  data: ChartPoint[];
  color?: string;
};

const WIDTH = 520;
const HEIGHT = 250;
const PADDING = 24;

function safeData(data: ChartPoint[]) {
  return data.filter((item) => Number.isFinite(item.value));
}

export function LineChart({ label, data, stroke = "#3b82f6", axisLabelFormatter, maxAxisLabels = 8 }: LineChartProps) {
  const series = safeData(data);
  const [tooltip, setTooltip] = useState<{ x: number; y: number; label: string; value: number } | null>(null);

  if (!series.length) {
    return <div className="empty-state empty-state--inline">Sem dados para o período.</div>;
  }

  const maxValue = Math.max(...series.map((item) => item.value), 1);
  const stepX = series.length === 1 ? WIDTH - PADDING * 2 : (WIDTH - PADDING * 2) / (series.length - 1);

  const coordinates = series.map((item, index) => ({
    ...item,
    x: PADDING + index * stepX,
    y: HEIGHT - PADDING - (item.value / maxValue) * (HEIGHT - PADDING * 2),
  }));
  const points = coordinates.map(({ x, y }) => `${x},${y}`).join(" ");

  const area = `${PADDING},${HEIGHT - PADDING} ${points} ${WIDTH - PADDING},${HEIGHT - PADDING}`;
  const axisStep = series.length <= maxAxisLabels ? 1 : Math.ceil((series.length - 1) / (maxAxisLabels - 1));

  const lastIndex = series.length - 1;
  const showAxisLabel = (index: number) =>
    index === lastIndex || (index % axisStep === 0 && lastIndex - index >= axisStep);

  return (
    <div className="chart-surface">
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="line-chart"
        role="img"
        aria-label={`${label}: ${series.length} pontos, máximo de ${formatNumber(maxValue)}`}
      >
        <polyline className="line-chart__area" points={area} />
        <polyline className="line-chart__line" points={points} style={{ stroke }} />
        {coordinates.map((point, index) => (
          <g
            key={`${point.label}-${index}`}
            onMouseEnter={() => setTooltip(point)}
            onMouseLeave={() => setTooltip(null)}
          >
            <circle cx={point.x} cy={point.y} r="12" className="line-chart__point-hitbox" />
            <circle cx={point.x} cy={point.y} r="5" className="line-chart__point" style={{ stroke }} />
          </g>
        ))}
      </svg>
      {tooltip ? (
        <div
          className="chart-tooltip"
          style={{
            left: `${(tooltip.x / WIDTH) * 100}%`,
            top: `${(tooltip.y / HEIGHT) * 100}%`,
          }}
        >
          <strong>{tooltip.label}</strong>
          <span>Envios: {formatNumber(tooltip.value)}</span>
        </div>
      ) : null}

      <div className="chart-axis" aria-hidden="true">
        {coordinates.map((point, index) =>
          showAxisLabel(index) ? (
            <span key={`${point.label}-${index}`} style={{ left: `${(point.x / WIDTH) * 100}%` }}>
              {axisLabelFormatter ? axisLabelFormatter(point.label, index) : point.label}
            </span>
          ) : null,
        )}
      </div>
    </div>
  );
}

export function BarChart({ data, color = "#3b82f6" }: BarChartProps) {
  const series = safeData(data);

  if (!series.length) {
    return <div className="empty-state empty-state--inline">Sem dados para o período.</div>;
  }

  const maxValue = Math.max(...series.map((item) => item.value), 1);

  return (
    <div className="bar-chart">
      {series.map((item) => {
        const width = `${(item.value / maxValue) * 100}%`;
        return (
          <div key={item.label} className="bar-chart__row">
            <div className="bar-chart__label">
              <strong>{item.label}</strong>
              <span>{formatNumber(item.value)}</span>
            </div>
            <div className="bar-chart__track">
              <div className="bar-chart__fill" style={{ width, background: color }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}
