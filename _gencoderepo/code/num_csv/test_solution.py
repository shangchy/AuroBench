from solution import parse_csv


def test_parse_csv():
    assert parse_csv('a,"b,c",d') == ["a","b,c","d"]
