from target import calculate


def test_math():
    assert calculate("2 + 3 * 4") == 14
    assert calculate("(1 + 1) / 4") == 0.5
