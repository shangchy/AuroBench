from data import process


def test_process():
    assert process([1, 2, 3]) == [2, 4, 6]
