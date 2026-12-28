from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from ai_group_platform.provider_circuit_breaker import (
    InMemoryProviderCircuitStore,
    ProviderCircuitOpen,
    ProviderCircuitPolicy,
    ProviderCircuitState,
)


T0 = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)


def policy():
    return ProviderCircuitPolicy(
        failure_threshold=3,
        failure_window=timedelta(seconds=60),
        open_duration=timedelta(seconds=30),
        half_open_lease=timedelta(seconds=10),
    )


def acquire(store, now=T0, account="acct-you", provider="you.com", service="search"):
    return store.try_acquire(
        account_ref=account, provider_id=provider, service_id=service,
        now=now, policy=policy(),
    )


def fail(store, now=T0, account="acct-you", provider="you.com", service="search"):
    return store.record_failure(
        account_ref=account, provider_id=provider, service_id=service,
        now=now, policy=policy(),
    )


def test_circuit_opens_after_threshold_within_rolling_failure_window():
    store = InMemoryProviderCircuitStore()
    assert acquire(store)
    assert fail(store).state == ProviderCircuitState.CLOSED
    assert fail(store, now=T0 + timedelta(seconds=10)).failure_count == 2
    opened = fail(store, now=T0 + timedelta(seconds=20))
    assert opened.state == ProviderCircuitState.OPEN
    assert opened.open_until == T0 + timedelta(seconds=50)
    assert not acquire(store, now=T0 + timedelta(seconds=49))


def test_failures_outside_window_reset_counter():
    store = InMemoryProviderCircuitStore()
    fail(store)
    row = fail(store, now=T0 + timedelta(seconds=61))
    assert row.state == ProviderCircuitState.CLOSED
    assert row.failure_count == 1
    assert row.window_started_at == T0 + timedelta(seconds=61)


def test_single_half_open_lease_allows_one_recovery_attempt():
    store = InMemoryProviderCircuitStore()
    for offset in (0, 1, 2):
        fail(store, now=T0 + timedelta(seconds=offset))
    recovery = T0 + timedelta(seconds=33)
    assert acquire(store, now=recovery)
    assert not acquire(store, now=recovery + timedelta(seconds=1))
    row = store.get(account_ref="acct-you", provider_id="you.com", service_id="search")
    assert row.state == ProviderCircuitState.HALF_OPEN
    assert row.half_open_lease_until == recovery + timedelta(seconds=10)


def test_half_open_success_closes_and_resets_breaker():
    store = InMemoryProviderCircuitStore()
    for offset in (0, 1, 2):
        fail(store, now=T0 + timedelta(seconds=offset))
    recovery = T0 + timedelta(seconds=33)
    assert acquire(store, now=recovery)
    row = store.record_success(
        account_ref="acct-you", provider_id="you.com", service_id="search",
        now=recovery + timedelta(seconds=1),
    )
    assert row.state == ProviderCircuitState.CLOSED
    assert row.failure_count == 0
    assert row.open_until is None
    assert acquire(store, now=recovery + timedelta(seconds=2))


def test_half_open_failure_reopens_for_full_cooldown():
    store = InMemoryProviderCircuitStore()
    for offset in (0, 1, 2):
        fail(store, now=T0 + timedelta(seconds=offset))
    recovery = T0 + timedelta(seconds=33)
    assert acquire(store, now=recovery)
    row = fail(store, now=recovery + timedelta(seconds=1))
    assert row.state == ProviderCircuitState.OPEN
    assert row.open_until == recovery + timedelta(seconds=31)


def test_account_provider_service_scopes_are_isolated():
    store = InMemoryProviderCircuitStore()
    for offset in (0, 1, 2):
        fail(store, now=T0 + timedelta(seconds=offset))
    assert not acquire(store, now=T0 + timedelta(seconds=3))
    assert acquire(store, now=T0 + timedelta(seconds=3), account="acct-exa", provider="exa")
    assert acquire(store, now=T0 + timedelta(seconds=3), service="other-search")


def test_concurrent_half_open_acquisition_grants_exactly_one_lease():
    store = InMemoryProviderCircuitStore()
    for offset in (0, 1, 2):
        fail(store, now=T0 + timedelta(seconds=offset))
    recovery = T0 + timedelta(seconds=33)
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: acquire(store, now=recovery), range(32)))
    assert sum(results) == 1


@pytest.mark.parametrize("value", [None, "2026-12-28T12:00:00Z"])
def test_circuit_timestamps_must_be_timezone_aware(value):
    store = InMemoryProviderCircuitStore()
    with pytest.raises(ValueError, match="timezone-aware"):
        acquire(store, now=value)


def test_circuit_policy_rejects_non_positive_thresholds_and_durations():
    with pytest.raises(ValueError, match="failure_threshold"):
        ProviderCircuitPolicy(failure_threshold=0)
    with pytest.raises(ValueError, match="open_duration"):
        ProviderCircuitPolicy(open_duration=timedelta(0))
