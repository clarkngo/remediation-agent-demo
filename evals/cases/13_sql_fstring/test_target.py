import sqlite3
from target import find_user


def test_find():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE users (id INTEGER, name TEXT)")
    c.execute("INSERT INTO users VALUES (1, 'ada')")
    assert find_user(c, "ada") == (1, "ada")
    assert find_user(c, "nobody") is None
