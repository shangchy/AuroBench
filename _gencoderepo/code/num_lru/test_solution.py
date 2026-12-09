from solution import LRUCache


def test_lru():
    cache = LRUCache(2)
    cache.put(1, 1)
    assert cache.get(1) == 1
