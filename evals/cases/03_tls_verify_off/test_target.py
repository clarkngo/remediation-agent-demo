from target import get_status


class Http:
    def get(self, url, **kw):
        self.kw = kw
        return type("R", (), {"status_code": 200})()


def test_status():
    h = Http()
    assert get_status("https://x", h) == 200
    assert h.kw["timeout"] == 3
