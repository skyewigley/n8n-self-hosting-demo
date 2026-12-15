from datetime import datetime, timedelta, timezone

from app.catalog import Catalog

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def test_same_product_within_a_time_bucket():
    catalog = Catalog(size=100, price_change_minutes=5)

    assert catalog.get(7, NOW) == catalog.get(7, NOW + timedelta(minutes=4))


def test_name_is_stable_but_prices_drift_across_buckets():
    catalog = Catalog(size=100, price_change_minutes=5)
    later = NOW + timedelta(minutes=5)

    names_now = [catalog.get(i, NOW).name for i in range(1, 101)]
    names_later = [catalog.get(i, later).name for i in range(1, 101)]
    prices_now = [catalog.get(i, NOW).price for i in range(1, 101)]
    prices_later = [catalog.get(i, later).price for i in range(1, 101)]

    assert names_now == names_later
    assert prices_now != prices_later


def test_ids_outside_the_catalog_return_none():
    catalog = Catalog(size=100, price_change_minutes=5)

    assert catalog.get(0, NOW) is None
    assert catalog.get(101, NOW) is None


def test_prices_end_in_99():
    catalog = Catalog(size=50, price_change_minutes=5)

    for product_id in range(1, 51):
        assert f"{catalog.get(product_id, NOW).price:.2f}".endswith(".99")


def test_page_returns_the_right_slice():
    catalog = Catalog(size=45, price_change_minutes=5)

    assert [p.id for p in catalog.page(1, 20, NOW)] == list(range(1, 21))
    assert [p.id for p in catalog.page(3, 20, NOW)] == list(range(41, 46))
    assert catalog.page(4, 20, NOW) == []
