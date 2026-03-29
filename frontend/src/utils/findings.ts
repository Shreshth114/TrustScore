import { FindingDTO } from '../types';

const SEVERITY_ORDER: Record<FindingDTO['severity'], number> = {
  Critical: 0,
  High: 1,
  Medium: 2,
  Low: 3,
};

export function sortFindings(findings: FindingDTO[]): FindingDTO[] {
  return [...findings].sort(
    (a, b) => SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity]
  );
}
