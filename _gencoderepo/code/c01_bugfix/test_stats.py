from stats import average


def test_average():
    assert average([1, 2, 3]) == 2.0
    assert average([]) is None
