from solution import is_balanced


def test_is_balanced():
    assert is_balanced('()[]{}') and not is_balanced('([)]')
