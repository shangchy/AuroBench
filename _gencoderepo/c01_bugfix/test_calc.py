import pytest
from calc import divide


def test_divide():
    assert divide(6, 3) == 2
    assert divide(10, 2) == 5


def test_divide_by_zero():
    with pytest.raises(ZeroDivisionError):
        divide(1, 0)
