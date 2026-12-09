from target import fingerprint


def test_stable_and_distinct():
    assert fingerprint(b"x") == fingerprint(b"x")
    assert fingerprint(b"x") != fingerprint(b"y")
