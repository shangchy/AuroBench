from solution import dedupe


def test_dedupe():
    assert dedupe([3,1,2,1]) == [3,1,2]
