import * as fc from 'fast-check';
import { getScoreLabel } from '../utils/scoring';

describe('Property 13: Score Band Labels Are Correct for All Scores', () => {
  it('returns correct label for all scores in [0, 100]', () => {
    // Feature: startup-grc-trust-score, Property 13: Score Band Labels Are Correct for All Scores
    fc.assert(
      fc.property(fc.integer({ min: 0, max: 100 }), (score) => {
        const label = getScoreLabel(score);
        if (score <= 39) return label === 'At Risk';
        if (score <= 69) return label === 'Developing';
        if (score <= 89) return label === 'Trusted';
        return label === 'Exemplary';
      }),
      { numRuns: 100 }
    );
  });
});
