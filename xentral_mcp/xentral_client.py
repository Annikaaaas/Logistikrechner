"""Thin HTTP client for the Xentral Ticket module.

STATUS: UNVERIFIED. The exact endpoint paths below are best-effort guesses
based on Xentral's classic/legacy REST API conventions (the same generation
DVK's other Xentral integrations already authenticate against, judging by
the XENTRAL_APP_NAME / XENTRAL_INIT_KEY handshake pattern). Nobody has
confirmed against the live instance that:

  1. these paths exist at all for the Ticket module, or
  2. a reply can be stored as a draft without Xentral auto-sending it.

Both must be verified against the real instance (see xentral_mcp/README.md,
"Offene Verifizierung") before any of this is pointed at production tickets.
Every path/action string here is overridable via environment variables so
verification doesn't require touching this file.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx


class XentralConfigError(RuntimeError):
    pass


class XentralApiError(RuntimeError):
    def __init__(self, status_code: int, body: str):
        super().__init__(f"Xentral API error {status_code}: {body}")
        self.status_code = status_code
        self.body = body


@dataclass
class XentralConfig:
    base_url: str
    api_token: str
    # Endpoint paths are configurable because they are UNVERIFIED against
    # the live instance. Override via env vars once confirmed in
    # {base_url}/www/api/docs.html.
    tickets_list_path: str = os.getenv("XENTRAL_TICKETS_LIST_PATH", "/api/ticket")
    ticket_get_path: str = os.getenv("XENTRAL_TICKET_GET_PATH", "/api/ticket/{ticket_id}")
    ticket_reply_path: str = os.getenv(
        "XENTRAL_TICKET_REPLY_PATH", "/api/ticket/{ticket_id}/comment"
    )
    ticket_status_path: str = os.getenv(
        "XENTRAL_TICKET_STATUS_PATH", "/api/ticket/{ticket_id}"
    )

    @classmethod
    def from_env(cls) -> "XentralConfig":
        base_url = os.getenv("XENTRAL_API_URL")
        api_token = os.getenv("XENTRAL_API_TOKEN")
        if not base_url or not api_token:
            raise XentralConfigError(
                "XENTRAL_API_URL and XENTRAL_API_TOKEN must be set as environment "
                "variables. Never hardcode them in source files."
            )
        return cls(base_url=base_url.rstrip("/"), api_token=api_token)


class XentralClient:
    def __init__(self, config: XentralConfig | None = None):
        self.config = config or XentralConfig.from_env()
        self._http = httpx.Client(
            base_url=self.config.base_url,
            headers={
                "Authorization": f"Bearer {self.config.api_token}",
                "Accept": "application/json",
            },
            timeout=30.0,
        )

    def close(self) -> None:
        self._http.close()

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        response = self._http.request(method, path, **kwargs)
        if response.status_code >= 400:
            raise XentralApiError(response.status_code, response.text)
        if not response.content:
            return None
        return response.json()

    def list_open_tickets(self, queue: str | None = None, since: str | None = None) -> Any:
        params: dict[str, str] = {"status": "open"}
        if queue:
            params["queue"] = queue
        if since:
            params["since"] = since
        return self._request("GET", self.config.tickets_list_path, params=params)

    def get_ticket(self, ticket_id: str) -> Any:
        path = self.config.ticket_get_path.format(ticket_id=ticket_id)
        return self._request("GET", path)

    def create_ticket_draft_reply(self, ticket_id: str, body: str) -> Any:
        path = self.config.ticket_reply_path.format(ticket_id=ticket_id)
        # NOTE: "draft": true is a guess at how a no-send flag might be named.
        # If the API has no such flag, this call may send the reply
        # immediately instead of drafting it — do not use in production
        # until that's confirmed. See xentral_mcp/README.md.
        return self._request("POST", path, json={"body": body, "draft": True})

    def set_ticket_status(self, ticket_id: str, status: str) -> Any:
        path = self.config.ticket_status_path.format(ticket_id=ticket_id)
        return self._request("PATCH", path, json={"status": status})
