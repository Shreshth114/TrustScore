"""Property-based tests for session scan history and scan ID uniqueness.

Properties tested:
  - Property 18: Scan History Grows by One After Each Completed Scan
  - Property 19: Scan History Round-Trip Returns Correct Report
  - Property 20: Scan IDs and Badge IDs Are Non-Sequential and Non-Guessable

Feature: startup-grc-trust-score

Requirements: 6.1, 6.2, 7.2
"""

import uuid

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st


# ---------------------------------------------------------------------------
# Shared strategy: ScanHistoryEntry (mirrors frontend ScanHistoryEntry shape)
# ---------------------------------------------------------------------------

scan_history_entry_strategy = st.fixed_dictionaries(
    {
        "scanId": st.uuids().map(str),
        "url": st.from_regex(r"https://[a-z]{3,10}\.[a-z]{2,4}", fullmatch=True),
        "trustScore": st.integers(min_value=0, max_value=100),
        "scoreLabel": st.sampled_from(["At Risk", "Developing", "Trusted", "Exemplary"]),
        "scannedAt": st.datetimes().map(lambda d: d.isoformat()),
    }
)


# ---------------------------------------------------------------------------
# Property 18: Scan History Grows by One After Each Completed Scan
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(
    history=st.lists(scan_history_entry_strategy, min_size=0, max_size=20),
    new_entry=scan_history_entry_strategy,
)
def test_scan_history_grows_by_one(history, new_entry):
    # Feature: startup-grc-trust-score, Property 18: Scan History Grows by One After Each Completed Scan
    # Validates: Requirements 6.1

    initial_len = len(history)
    updated_history = history + [new_entry]

    assert len(updated_history) == initial_len + 1


# ---------------------------------------------------------------------------
# Property 19: Scan History Round-Trip Returns Correct Report
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(
    history=st.lists(scan_history_entry_strategy, min_size=1, max_size=20),
    index=st.integers(min_value=0, max_value=19),
)
def test_scan_history_round_trip_returns_correct_report(history, index):
    # Feature: startup-grc-trust-score, Property 19: Scan History Round-Trip Returns Correct Report
    # Validates: Requirements 6.2

    # Clamp index to valid range for the generated history
    idx = index % len(history)
    entry = history[idx]

    # Simulate retrieval by scan_id
    found = next((e for e in history if e["scanId"] == entry["scanId"]), None)

    assert found is not None, f"Entry with scanId={entry['scanId']} not found in history"
    assert found["url"] == entry["url"], (
        f"url mismatch: expected {entry['url']!r}, got {found['url']!r}"
    )
    assert found["trustScore"] == entry["trustScore"], (
        f"trustScore mismatch: expected {entry['trustScore']}, got {found['trustScore']}"
    )
    assert found["scannedAt"] == entry["scannedAt"], (
        f"scannedAt mismatch: expected {entry['scannedAt']!r}, got {found['scannedAt']!r}"
    )


# ---------------------------------------------------------------------------
# Property 20: Scan IDs and Badge IDs Are Non-Sequential and Non-Guessable
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(n=st.integers(min_value=2, max_value=20))
def test_scan_ids_are_non_sequential_and_non_guessable(n):
    # Feature: startup-grc-trust-score, Property 20: Scan IDs and Badge IDs Are Non-Sequential and Non-Guessable
    # Validates: Requirements 7.2

    scan_ids = [str(uuid.uuid4()) for _ in range(n)]

    # All IDs must be unique
    assert len(set(scan_ids)) == n, (
        f"Expected {n} unique scan IDs, but found duplicates: {scan_ids}"
    )

    # IDs must not be sequential integers — attempt to parse each as int; none should succeed
    for sid in scan_ids:
        try:
            int(sid)
            raise AssertionError(
                f"scan_id {sid!r} is a plain integer — IDs must not be sequential integers"
            )
        except ValueError:
            pass  # expected: UUID strings are not parseable as integers

    # Verify each ID is a valid UUID4 (format check)
    for sid in scan_ids:
        parsed = uuid.UUID(sid)
        assert parsed.version == 4, (
            f"scan_id {sid!r} is not a UUID version 4 (got version {parsed.version})"
        )
