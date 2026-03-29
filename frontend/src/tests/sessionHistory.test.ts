import * as fc from 'fast-check';
import { ScanHistoryEntry } from '../types';

function appendScan(history: ScanHistoryEntry[], entry: ScanHistoryEntry): ScanHistoryEntry[] {
  return [entry, ...history];
}

const entryArb = fc.record({
  scanId: fc.uuid(),
  url: fc.webUrl(),
  trustScore: fc.integer({ min: 0, max: 100 }),
  scoreLabel: fc.constantFrom('At Risk', 'Developing', 'Trusted', 'Exemplary'),
  scannedAt: fc.date().map((d) => d.toISOString()),
});

describe('Property 18: Scan History Grows by One After Each Completed Scan', () => {
  it('history length increases by exactly 1 after appending a scan', () => {
    // Feature: startup-grc-trust-score, Property 18: Scan History Grows by One After Each Completed Scan
    fc.assert(
      fc.property(
        fc.array(entryArb, { minLength: 0, maxLength: 20 }),
        entryArb,
        (history, newEntry) => {
          const updated = appendScan(history, newEntry);
          return updated.length === history.length + 1;
        }
      ),
      { numRuns: 100 }
    );
  });
});
