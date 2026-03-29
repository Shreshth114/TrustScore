// Requirements: 4.2

interface TrustScoreGaugeProps {
  score: number;
  label: string;
}

function getColor(score: number): string {
  if (score >= 90) return '#15803d';
  if (score >= 70) return '#16a34a';
  if (score >= 40) return '#ea580c';
  return '#dc2626';
}

function polarToCartesian(cx: number, cy: number, r: number, angleDeg: number) {
  const rad = (angleDeg * Math.PI) / 180;
  return { x: cx + r * Math.cos(rad), y: cy - r * Math.sin(rad) };
}

export default function TrustScoreGauge({ score, label }: TrustScoreGaugeProps) {
  const cx = 110, cy = 100, r = 80, sw = 16;
  const clampedScore = Math.max(0, Math.min(100, score));
  const color = getColor(clampedScore);

  const bgStart = polarToCartesian(cx, cy, r, 180);
  const bgEnd   = polarToCartesian(cx, cy, r, 0);
  const bgArc   = `M ${bgStart.x.toFixed(2)} ${bgStart.y.toFixed(2)} A ${r} ${r} 0 0 1 ${bgEnd.x.toFixed(2)} ${bgEnd.y.toFixed(2)}`;

  const fgAngle  = 180 - (clampedScore / 100) * 180;
  const fgEnd    = polarToCartesian(cx, cy, r, fgAngle);
  const largeArc = clampedScore > 50 ? 1 : 0;
  const fgArc    = clampedScore > 0
    ? `M ${bgStart.x.toFixed(2)} ${bgStart.y.toFixed(2)} A ${r} ${r} 0 ${largeArc} 1 ${fgEnd.x.toFixed(2)} ${fgEnd.y.toFixed(2)}`
    : null;

  return (
    <div className="flex flex-col items-center animate-slide-up" data-testid="trust-score-gauge">
      <svg viewBox="0 0 220 115" width="240" height="125" aria-label={`Trust Score: ${score} — ${label}`} role="img">
        {/* Track */}
        <path d={bgArc} fill="none" stroke="currentColor" className="text-gray-200 dark:text-gray-700" strokeWidth={sw} strokeLinecap="round" />
        {/* Fill */}
        {fgArc && (
          <path d={fgArc} fill="none" stroke={color} strokeWidth={sw} strokeLinecap="round" style={{ filter: `drop-shadow(0 0 6px ${color}55)` }} />
        )}
        {/* Score */}
        <text x={cx} y={cy - 6} textAnchor="middle" fontSize="36" fontWeight="800" fill={color} fontFamily="system-ui, sans-serif">
          {clampedScore}
        </text>
        {/* /100 */}
        <text x={cx} y={cy + 14} textAnchor="middle" fontSize="11" fill="currentColor" className="text-gray-400" fontFamily="system-ui, sans-serif" opacity="0.6">
          / 100
        </text>
      </svg>
      <span className="text-base font-bold mt-1" style={{ color }}>{label}</span>
    </div>
  );
}
