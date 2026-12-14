from __future__ import annotations

import json

from src.suppression_service import BounceNotice, InfraiEmailClient, decide_hard_bounce


class Reply:
    status = 200

    def __init__(self, data):
        self.data = data

    def read(self):
        return json.dumps({"ok": True, "data": self.data}).encode("utf-8")


def test_hard_bounce_is_added_once_and_becomes_suppressed():
    calls = []
    states = iter([{"suppressed": False}, {"suppressed": True}])

    def opener(request):
        calls.append((request.method, request.full_url, request.data))
        if request.method == "GET":
            return Reply(next(states))
        return Reply({"suppressed": True})

    client = InfraiEmailClient(api_key="test-key", opener=opener)
    first = decide_hard_bounce(BounceNotice("player@example.com", True), client)
    second = decide_hard_bounce(BounceNotice("player@example.com", True), client)

    assert first.suppressed is True
    assert second.reason == "already suppressed"
    assert [method for method, _, _ in calls] == ["GET", "POST", "GET"]
    assert json.loads(calls[1][2]) == {"email": "player@example.com"}

