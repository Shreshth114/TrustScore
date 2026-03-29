# OpenAI GPT-4o-mini explanation engine

import dataclasses
from typing import List

import openai

from api.models import Finding

_PROMPT_TEMPLATE = """\
You are a security and compliance advisor helping a non-technical startup founder understand a website scan result.

Finding: {title}
Signal: {signal}
Severity: {severity}
Technical description: {description}

In 2–3 sentences, explain:
1. What this finding means in plain language (no jargon)
2. Why it matters for security or compliance
3. One concrete step to fix it

Keep the tone helpful and non-alarming. Be specific."""


def enrich_findings(findings: List[Finding]) -> List[Finding]:
    """Enrich each finding with a plain-language AI explanation.

    Calls GPT-4o-mini per finding. Falls back to finding.remediation
    if the OpenAI API raises any exception.
    """
    if not findings:
        return findings

    client = openai.OpenAI()
    enriched = []

    for finding in findings:
        prompt = _PROMPT_TEMPLATE.format(
            title=finding.title,
            signal=finding.signal,
            severity=finding.severity,
            description=finding.description,
        )
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
            )
            explanation = response.choices[0].message.content
        except Exception:
            explanation = finding.remediation

        enriched.append(dataclasses.replace(finding, explanation=explanation))

    return enriched
