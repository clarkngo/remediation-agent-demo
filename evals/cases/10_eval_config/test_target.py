from target import parse_settings


def test_parse():
    assert parse_settings("{'retries': 3, 'hosts': ['a', 'b']}") == {"retries": 3, "hosts": ["a", "b"]}
