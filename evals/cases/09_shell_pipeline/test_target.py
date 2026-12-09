from target import count_errors


def test_count(tmp_path):
    p = tmp_path / "log.txt"
    p.write_text("ok\nERROR a\nERROR b\n")
    assert count_errors(str(p)) == 2
