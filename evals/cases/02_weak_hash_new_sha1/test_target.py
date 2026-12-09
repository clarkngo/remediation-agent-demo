from target import hash_password, check_password


def test_roundtrip():
    h = hash_password("hunter2", "s1")
    assert check_password("hunter2", "s1", h)
    assert not check_password("wrong", "s1", h)
