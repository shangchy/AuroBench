from solution import find_max


def test_find_max():
    assert find_max([1,3,2]) == 3 and find_max([]) is None
