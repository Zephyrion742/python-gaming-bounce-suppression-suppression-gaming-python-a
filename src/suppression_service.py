"""Typed hard-bounce decision and the small Infrai boundary it needs."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status
        self.detail = detail


@dataclass(frozen=True)
class BounceNotice:
    player_email: str
    hard_bounce: bool


@dataclass(frozen=True)
class SuppressionDecision:
    email: str
    suppressed: bool
    reason: str


class InfraiEmailClient:
    def __init__(self, api_key: str | None = None, opener: Any = urllib.request.urlopen):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.opener = opener

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"https://api.infrai.cc{path}",
            data=body,
            method=method,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                response = self.opener(request)
                envelope = json.loads(response.read().decode("utf-8"))
                if not envelope.get("ok"):
                    error = envelope.get("error", {})
                    raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status)
                return envelope.get("data")
            except urllib.error.HTTPError as error:
                envelope = json.loads(error.read().decode("utf-8"))
                if not envelope.get("ok"):
                    detail = envelope.get("error", {})
                    if error.code == 429 and attempt < 2:
                        delay = int(error.headers.get("Retry-After", "1"))
                        time.sleep(delay * (2**attempt))
                        continue
                    raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, error.code) from error
                raise
        raise InfraiError("RETRY_EXHAUSTED", {}, 429)

    def suppression_check(self, email: str) -> Any:
        encoded = urllib.parse.quote(email, safe="")
        return self._request("GET", f"/v1/email/suppression/check/{encoded}")

    def suppression_add(self, email: str) -> Any:
        return self._request("POST", "/v1/email/suppression/add", {"email": email})


def decide_hard_bounce(notice: BounceNotice, client: InfraiEmailClient) -> SuppressionDecision:
    """Only a hard bounce changes delivery state; repeated notices remain harmless."""
    current = client.suppression_check(notice.player_email)
    already_suppressed = bool(current.get("suppressed", False)) if isinstance(current, dict) else False
    if not notice.hard_bounce:
        return SuppressionDecision(notice.player_email, already_suppressed, "soft bounce stays eligible")
    if already_suppressed:
        return SuppressionDecision(notice.player_email, True, "already suppressed")
    client.suppression_add(notice.player_email)
    return SuppressionDecision(notice.player_email, True, "hard bounce added")

