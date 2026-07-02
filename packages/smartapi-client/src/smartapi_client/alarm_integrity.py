"""Resilient alarm fetch — detect Smart API truncation and auto-retry."""

from __future__ import annotations

from dataclasses import dataclass

from smartapi_client.client import SmartAPIClient, extract_alarm_total


@dataclass(frozen=True)
class AlarmFetchResult:
    alarms: list[dict]
    expected_total: int | None
    summary_total: int | None
    count_total: int | None
    fetched_count: int
    mismatch_before_retry: bool
    retried: bool
    recovered: bool
    mismatch_message: str | None


def mismatch_message(
    *,
    fetched: int | None,
    summary_total: int | None,
    count_total: int | None,
) -> str | None:
    reference = summary_total if summary_total is not None else count_total
    if reference is None or fetched is None:
        return None
    if reference != fetched:
        return f"Smart API reporta {reference} alarmes, coleta obteve {fetched}"
    return None


async def probe_alarm_totals(client: SmartAPIClient) -> tuple[int | None, int | None]:
    summary = await client.get_alarm_summary()
    count = await client.get_alarm_count()
    return extract_alarm_total(summary), extract_alarm_total(count)


async def fetch_active_alarms_resilient(client: SmartAPIClient) -> AlarmFetchResult:
    """Fetch active alarms; on count mismatch, force severity merge and retry once."""
    summary_total, count_total = await probe_alarm_totals(client)
    expected = summary_total if summary_total is not None else count_total

    alarms = await client.get_alarm_state(normalized=False)
    fetched = len(alarms)
    msg = mismatch_message(
        fetched=fetched,
        summary_total=summary_total,
        count_total=count_total,
    )
    if msg is None:
        return AlarmFetchResult(
            alarms=alarms,
            expected_total=expected,
            summary_total=summary_total,
            count_total=count_total,
            fetched_count=fetched,
            mismatch_before_retry=False,
            retried=False,
            recovered=False,
            mismatch_message=None,
        )

    alarms = await client.get_alarm_state(normalized=False, force_severity_merge=True)
    fetched_retry = len(alarms)
    msg_after = mismatch_message(
        fetched=fetched_retry,
        summary_total=summary_total,
        count_total=count_total,
    )
    return AlarmFetchResult(
        alarms=alarms,
        expected_total=expected,
        summary_total=summary_total,
        count_total=count_total,
        fetched_count=fetched_retry,
        mismatch_before_retry=True,
        retried=True,
        recovered=msg_after is None,
        mismatch_message=msg_after or msg,
    )
