"""Unit tests for api/ai/explainer.py — Requirements: 8.1"""

from unittest.mock import MagicMock, patch

import pytest

from api.ai.explainer import enrich_findings
from api.models import Finding, Severity


def _make_finding(**kwargs) -> Finding:
    defaults = dict(
        finding_id="f1",
        title="Missing CSP",
        description="Content-Security-Policy header is absent.",
        severity=Severity.HIGH,
        signal="Content-Security-Policy header",
        remediation="Add a Content-Security-Policy header to your server responses.",
        explanation="",
    )
    defaults.update(kwargs)
    return Finding(**defaults)


class TestEnrichFindings:
    def test_empty_list_returns_empty(self):
        """Calling enrich_findings([]) returns an empty list."""
        result = enrich_findings([])
        assert result == []

    def test_explanation_populated_from_api(self):
        """When OpenAI returns a response, explanation is set to the response content."""
        finding = _make_finding()

        mock_message = MagicMock()
        mock_message.content = "Test explanation"
        mock_choice = MagicMock()
        mock_choice.message = mock_message
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch("api.ai.explainer.openai.OpenAI", return_value=mock_client):
            result = enrich_findings([finding])

        assert len(result) == 1
        assert result[0].explanation == "Test explanation"

    def test_fallback_on_exception(self):
        """When OpenAI raises any exception, explanation falls back to remediation."""
        finding = _make_finding()

        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = Exception("API unavailable")

        with patch("api.ai.explainer.openai.OpenAI", return_value=mock_client):
            result = enrich_findings([finding])

        assert len(result) == 1
        assert result[0].explanation == finding.remediation

    def test_original_findings_not_mutated(self):
        """enrich_findings returns new Finding instances; originals are unchanged."""
        finding = _make_finding(explanation="original")

        mock_message = MagicMock()
        mock_message.content = "New explanation"
        mock_choice = MagicMock()
        mock_choice.message = mock_message
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch("api.ai.explainer.openai.OpenAI", return_value=mock_client):
            result = enrich_findings([finding])

        assert finding.explanation == "original"
        assert result[0].explanation == "New explanation"

    def test_multiple_findings_each_get_explanation(self):
        """Each finding in the list is enriched independently."""
        findings = [_make_finding(finding_id=f"f{i}") for i in range(3)]

        call_count = 0

        def fake_create(**kwargs):
            nonlocal call_count
            call_count += 1
            msg = MagicMock()
            msg.content = f"Explanation {call_count}"
            choice = MagicMock()
            choice.message = msg
            resp = MagicMock()
            resp.choices = [choice]
            return resp

        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = fake_create

        with patch("api.ai.explainer.openai.OpenAI", return_value=mock_client):
            result = enrich_findings(findings)

        assert len(result) == 3
        assert result[0].explanation == "Explanation 1"
        assert result[1].explanation == "Explanation 2"
        assert result[2].explanation == "Explanation 3"
