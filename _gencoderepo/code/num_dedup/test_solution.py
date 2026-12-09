from solution import dedupe


def test_dedupe():
    assert dedupe([1,2,2,3]) == [1,2,3]
