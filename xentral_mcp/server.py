"""MCP server exposing the Xentral Ticket module as Claude tools.

Run locally (stdio, for use with Claude Code / Claude Desktop):

    python -m xentral_mcp.server

Run as a remote server (for a Custom Connector in claude.ai):

    python -m xentral_mcp.server --http

Required environment variables: XENTRAL_API_URL, XENTRAL_API_TOKEN.
Never put real values for these in source files or commit them to git.
"""

from __future__ import annotations

import sys
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from xentral_mcp.xentral_client import XentralClient

mcp = FastMCP(
    name="xentral-tickets",
    instructions=(
        "Tools for reading and drafting replies to customer service tickets "
        "in Xentral (DR. VIVIEN KARL GmbH). Ticket endpoints are UNVERIFIED "
        "against the live instance -- see xentral_mcp/README.md before relying "
        "on this in production. create_ticket_draft_reply must only ever store "
        "a draft; if the API turns out to auto-send instead, stop using it "
        "immediately."
    ),
)

_client: XentralClient | None = None


def get_client() -> XentralClient:
    global _client
    if _client is None:
        _client = XentralClient()
    return _client


@mcp.tool(
    annotations=ToolAnnotations(
        title="List open Xentral tickets",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=True,
    )
)
def list_open_tickets(queue: str | None = None, since: str | None = None) -> Any:
    """List open tickets from the Xentral Ticket module.

    Args:
        queue: Optional queue/category name to filter by.
        since: Optional ISO date to only return tickets updated after it.

    Returns each ticket's ID, date, sender, subject, and queue/category.
    """
    return get_client().list_open_tickets(queue=queue, since=since)


@mcp.tool(
    annotations=ToolAnnotations(
        title="Read a Xentral ticket",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=True,
    )
)
def get_ticket(ticket_id: str) -> Any:
    """Fetch a single ticket's full message history, order number (if any),
    and customer data."""
    return get_client().get_ticket(ticket_id)


@mcp.tool(
    annotations=ToolAnnotations(
        title="Save a draft reply on a Xentral ticket (never auto-sends)",
        readOnlyHint=False,
        destructiveHint=True,
        idempotentHint=False,
        openWorldHint=True,
    )
)
def create_ticket_draft_reply(ticket_id: str, body: str) -> Any:
    """Store `body` as a draft reply on the given ticket, WITHOUT sending it.

    This is a mutating action against a real customer-facing system and is
    UNVERIFIED: it is not yet confirmed that Xentral supports draft-only
    replies via this API. Requires human approval before every call. Annika
    reviews and clicks send in Xentral herself -- this tool must never
    trigger delivery to the customer.
    """
    return get_client().create_ticket_draft_reply(ticket_id, body)


@mcp.tool(
    annotations=ToolAnnotations(
        title="Set a Xentral ticket's status",
        readOnlyHint=False,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=True,
    )
)
def set_ticket_status(ticket_id: str, status: str) -> Any:
    """Set a ticket's status (e.g. "in Bearbeitung") so it's visible that
    Claude/Annika already looked at it."""
    return get_client().set_ticket_status(ticket_id, status)


if __name__ == "__main__":
    if "--http" in sys.argv:
        mcp.run(transport="streamable-http")
    else:
        mcp.run()
