import os
from target import write_report


def test_write():
    p = write_report("hello")
    assert p.endswith(".txt")
    assert open(p).read() == "hello"
    os.remove(p)
