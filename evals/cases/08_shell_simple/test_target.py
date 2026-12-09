from target import line_count


def test_count(tmp_path):
    p = tmp_path / "f.txt"
    p.write_text("a\nb\nc\n")
    assert line_count(str(p)) == 3
