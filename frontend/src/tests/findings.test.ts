import * as fc from 'fast-check';
import { sortFindings } from '../utils/findings';
import { FindingDTO } from '../types';

const severities: FindingDTO['severity'][] = ['Critical', 'High', 'Medium', 'Low'];
const SEVERITY_ORDER = { Critical: 0, High: 1, Medium: 2, Low: 3 };

const findingArb = fc.record({
  finding_id: fc.uuid(),
  title: fc.string({ minLength: 1 }),
  description: fc.string(),
  severity: fc.constantFrom(...severities),
  signal: fc.string({ minLength: 1 }),
  remediation: fc.string(),
  explanation: fc.string(),
});

describe('Property 12: Findings Are Sorted Critical → High → Medium → Low', () => {
  it('sorted findings have no lower-severity item before higher-severity item', () => {
    // Feature: startup-grc-trust-score, Property 12: Findings Are Sorted Critical → High → Medium → Low
    fc.assert(
      fc.property(fc.array(findingArb, { minLength: 0, maxLength: 20 }), (findings) => {
        const sorted = sortFindings(findings);
        for (let i = 0; i < sorted.length - 1; i++) {
          if (SEVERITY_ORDER[sorted[i].severity] > SEVERITY_ORDER[sorted[i + 1].severity]) {
            return false;
          }
        }
        return true;
      }),
      { numRuns: 100 }
    );
  });
});
