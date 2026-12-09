from target import cache_key


def test_key():
    assert len(cache_key("https://x")) == 32
