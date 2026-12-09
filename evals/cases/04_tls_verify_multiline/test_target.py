from target import post_event


class Http:
    def post(self, url, **kw):
        self.kw = kw
        return type("R", (), {"status_code": 201})()


def test_post():
    h = Http()
    assert post_event("https://x", {"a": 1}, h) == 201
    assert h.kw["json"] == {"a": 1}
