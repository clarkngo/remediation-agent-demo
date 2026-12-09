from target import save, load


def test_roundtrip(tmp_path):
    p = str(tmp_path / "c.bin")
    save(p, {"user": "ada", "scores": [1, 2]})
    assert load(p) == {"user": "ada", "scores": [1, 2]}
