from cloudops_analytics_engine.cache import summary_cache_key


def test_cache_key_is_deterministic():

    assert summary_cache_key(1, "orders-service") == (
        summary_cache_key(1, "orders-service")
    )


def test_new_revision_changes_cache_key():

    assert summary_cache_key(1, None) != (summary_cache_key(2, None))


def test_different_services_have_different_cache_keys():

    assert summary_cache_key(1, "orders-service") != (
        summary_cache_key(1, "payments-service")
    )


def test_unfiltered_summary_has_distinct_cache_key():

    assert summary_cache_key(1, None) != (summary_cache_key(1, "all"))
