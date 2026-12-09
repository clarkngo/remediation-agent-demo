from app import inventory


class FakeResp:
    def __init__(self, data):
        self._data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self._data


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, **kw):
        self.calls.append((url, kw))
        return FakeResp([{"name": "bolt", "qty": 3}])


def test_fetch_items():
    s = FakeSession()
    assert inventory.fetch_items(s) == [{"name": "bolt", "qty": 3}]
    assert s.calls[0][1]["timeout"] == 5


def test_checksum_is_stable_and_distinct():
    assert inventory.checksum(b"a") == inventory.checksum(b"a")
    assert inventory.checksum(b"a") != inventory.checksum(b"b")


def test_render_report():
    assert inventory.render_report([{"name": "bolt", "qty": 3}]) == "bolt: 3\n"
