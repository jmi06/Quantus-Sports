# Store requests in cache keyed by sport -> league -> bucket.
cache = {}


def get_cache_entry(sport, league, key):
    sport_cache = cache.setdefault(sport, {})
    league_cache = sport_cache.setdefault(league, {})
    return league_cache.setdefault(key, {"data": {}, "timestamp": 0})