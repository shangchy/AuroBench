from solution import is_valid_email


def test_is_valid_email():
    assert is_valid_email('a@b.com') and not is_valid_email('ab.com')
