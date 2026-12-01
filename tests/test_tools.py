import time

import httpx
import pytest

from vega_agent.auth import verify_grant
from vega_agent.tools import AuthorizationDenied, GoalStopped, RunContext, build_tools, execute


def context(credentials, handler):
    settings, _, _, token = credentials
    client = httpx.AsyncClient(
        base_url=settings.callback_origin, transport=httpx.MockTransport(handler)
    )
    return RunContext(
        verify_grant(token, settings), token, "service", client, "run-one", time.monotonic() + 20
    )


def test_schema_does_not_expose_authority():
    tools = build_tools()
    assert len(tools) == 5
    for tool in tools:
        schema = tool.tool_call_schema.model_json_schema()
        assert "runtime" not in schema["properties"]
        assert "grant" not in str(schema)
        assert tool.args_schema.model_config["extra"] == "forbid"


async def test_validation_can_be_repaired(credentials):
    ctx = context(
        credentials, lambda req: httpx.Response(400, json={"error": "Choose a listed currency"})
    )
    try:
        result = await execute("vega_update_application", {"currency": "invalid"}, ctx, "tool-1")
        assert result["success"] is False
        assert ctx.repairs == 1
    finally:
        await ctx.client.aclose()


@pytest.mark.parametrize("status", [401, 403])
async def test_denial_is_not_repaired(credentials, status):
    ctx = context(credentials, lambda req: httpx.Response(status))
    try:
        with pytest.raises(AuthorizationDenied):
            await execute("vega_read_application", {}, ctx, "tool-1")
        assert ctx.repairs == 0
    finally:
        await ctx.client.aclose()


async def test_uncertain_write_looks_up_receipt_never_replays(credentials):
    calls = []

    def handler(req):
        calls.append(req.method)
        if req.method == "POST":
            raise httpx.ReadTimeout("Uncertain write", request=req)
        return httpx.Response(200, json={"success": True, "data": {"receiptId": "receipt-one"}})

    ctx = context(credentials, handler)
    try:
        result = await execute("vega_update_application", {"currency": "GBP"}, ctx, "tool-1")
        assert result["data"]["receiptId"] == "receipt-one"
        assert calls == ["POST", "GET"]
    finally:
        await ctx.client.aclose()


async def test_unknown_write_outcome_stops(credentials):
    def handler(req):
        if req.method == "POST":
            raise httpx.ReadTimeout("Uncertain", request=req)
        return httpx.Response(404)

    ctx = context(credentials, handler)
    try:
        with pytest.raises(GoalStopped):
            await execute("vega_update_application", {"currency": "GBP"}, ctx, "tool-1")
    finally:
        await ctx.client.aclose()


async def test_cancellation_prevents_callback(credentials):
    def handler(req):
        raise AssertionError("Cancelled goals must not call the API")

    ctx = context(credentials, handler)
    ctx.cancelled.set()
    try:
        with pytest.raises(GoalStopped):
            await execute("vega_update_application", {"currency": "GBP"}, ctx, "tool-1")
    finally:
        await ctx.client.aclose()


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"success": True, "data": None}),
    ],
)
async def test_unreadable_write_result_stops_without_repair_or_replay(credentials, response):
    calls = []

    def handler(req):
        calls.append(req.method)
        return response

    ctx = context(credentials, handler)
    try:
        with pytest.raises(GoalStopped):
            await execute("vega_update_application", {"currency": "GBP"}, ctx, "write-one")
        assert calls == ["POST"]
        assert ctx.repairs == 0
    finally:
        await ctx.client.aclose()
