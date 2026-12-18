from django.core.cache import cache

STATS_CACHE_KEY = "tickets:stats"


def get_cached_stats():
    return cache.get(STATS_CACHE_KEY)


def set_cached_stats(data, timeout=60):
    cache.set(STATS_CACHE_KEY, data, timeout=timeout)


def invalidate_stats():
    cache.delete(STATS_CACHE_KEY)