# Weighted composite Trust_Score formula


def compute_trust_score(gov: float, risk: float, comp: float) -> int:
    """Compute the composite Trust_Score from the three sub-scores.

    Formula: round(gov * 0.30 + risk * 0.40 + comp * 0.30)
    Result is clamped to [0, 100].
    """
    raw = gov * 0.30 + risk * 0.40 + comp * 0.30
    return max(0, min(100, round(raw)))


def get_score_label(score: int) -> str:
    """Return the Trust_Score band label for a given score.

    Bands:
      0–39:   "At Risk"
      40–69:  "Developing"
      70–89:  "Trusted"
      90–100: "Exemplary"
    """
    if score <= 39:
        return "At Risk"
    elif score <= 69:
        return "Developing"
    elif score <= 89:
        return "Trusted"
    else:
        return "Exemplary"
