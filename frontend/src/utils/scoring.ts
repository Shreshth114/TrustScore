export function getScoreLabel(score: number): string {
  if (score <= 39) return 'At Risk';
  if (score <= 69) return 'Developing';
  if (score <= 89) return 'Trusted';
  return 'Exemplary';
}
