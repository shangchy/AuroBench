from parse import parse_kv


def test_parse_kv():
    assert parse_kv('a:b,c:d') == {'a': 'b', 'c': 'd'}
