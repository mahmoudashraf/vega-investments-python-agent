import asyncio
import hashlib
import json
import time
from dataclasses import dataclass, field
from importlib.resources import files
from typing import Annotated, Any, Literal

import httpx
from langchain.tools import ToolRuntime
from langchain_core.tools import InjectedToolArg, StructuredTool
from pydantic import ConfigDict, Field, create_model

from vega_agent.auth import TOOLS, Principal
from vega_agent.budget import UsageLedger

CONTRACT = json.loads(files("vega_agent").joinpath("contract.json").read_text())


class AuthorizationDenied(Exception):
    pass


class GoalStopped(Exception):
    pass


@dataclass
class RunContext:
    principal: Principal
    grant: str = field(repr=False)
    service_key: str = field(repr=False)
    client: httpx.AsyncClient = field(repr=False)
    run_id: str
    deadline: float
    max_calls: int = 40
    max_repairs: int = 12
    model_calls: int = 0
    repairs: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    tool_steps: list[dict[str, Any]] = field(default_factory=list)
    cancelled: asyncio.Event = field(default_factory=asyncio.Event, repr=False)
    ledger: UsageLedger | None = field(default=None, repr=False)
    input_rate: float = 2.5
    output_rate: float = 15
    max_output_tokens: int = 2048

    def check(self) -> None:
        if self.cancelled.is_set() or time.monotonic() >= self.deadline:
            raise GoalStopped(
                "Goal cancelled or its deadline was reached. Saved writes are retained."
            )


def argument_schema(action: dict[str, Any]) -> Any:
    properties: dict[str, Any] = {}
    for parameter in action["params"]:
        options = parameter.get("allowedValues")
        annotation = Literal[tuple(options)] if options else str
        properties[parameter["name"]] = (
            annotation | None,
            Field(default=None, description=parameter["description"], max_length=1000),
        )
    properties["runtime"] = (Annotated[Any, InjectedToolArg], Field(exclude=True))
    return create_model(
        action["name"] + "Parameters", __config__=ConfigDict(extra="forbid"), **properties
    )


async def execute(
    action: str, params: dict[str, Any], context: RunContext, tool_call_id: str
) -> dict[str, Any]:
    context.check()
    if action not in TOOLS:
        raise AuthorizationDenied("Capability is not in the verified grant")
    key = "py-" + hashlib.sha256(f"{context.run_id}:{tool_call_id}".encode()).hexdigest()
    headers = {"Authorization": f"Bearer {context.grant}", "X-VEGA-PYTHON-KEY": context.service_key}
    write = action == "vega_update_application"
    payload = {"actionId": action, "params": params, "idempotencyKey": key}
    try:
        response = await context.client.post(
            "/api/internal/python/actions/execute", json=payload, headers=headers
        )
    except (httpx.TimeoutException, httpx.NetworkError):
        if not write:
            return {"success": False, "error": "Read transport unavailable; no result obtained."}
        # Never replay an uncertain write. Ask the same owner-scoped receipt ledger.
        try:
            receipt = await context.client.get(
                "/api/internal/python/receipts/" + key, headers=headers
            )
            if receipt.status_code == 200:
                response = receipt
            else:
                raise GoalStopped("Write outcome uncertain. Inspect saved state before retrying.")
        except httpx.HTTPError as exc:
            raise GoalStopped("Write outcome uncertain; do not repeat the write.") from exc
    if response.status_code in (401, 403):
        raise AuthorizationDenied(
            "The business API denied this operation; no authority repair allowed"
        )
    if response.status_code in (400, 404, 409, 422):
        context.repairs += 1
        if context.repairs > context.max_repairs:
            raise GoalStopped("The configured validation-repair allowance was reached")
        error = response.json().get("error", "Invalid capability parameters")
        context.tool_steps.append({"action": action, "success": False, "write": write})
        return {
            "success": False,
            "validation": error,
            "instruction": "Use the observed contracts and known facts to correct arguments.",
        }
    if response.status_code != 200:
        raise GoalStopped("Business service unavailable; saved state must be checked")
    try:
        result: dict[str, Any] = response.json()
    except ValueError as exc:
        raise GoalStopped(
            "The operation returned an unreadable result. Inspect saved state; "
            "do not repeat an uncertain write."
        ) from exc
    if (
        not isinstance(result, dict)
        or result.get("success") is not True
        or not isinstance(result.get("data"), dict)
    ):
        raise GoalStopped(
            "No usable business result was returned. Inspect saved state before retrying."
        )
    context.tool_steps.append(
        {
            "action": action,
            "success": result.get("success") is True,
            "write": write,
            "receiptId": result.get("data", {}).get("receiptId"),
        }
    )
    return result


def build_tools() -> list[StructuredTool]:
    tools = []
    for action in CONTRACT["actions"]:

        def adapter(name: str) -> Any:
            async def call(runtime: ToolRuntime[RunContext], **kwargs: Any) -> dict[str, Any]:
                if not runtime.tool_call_id:
                    raise GoalStopped("The tool invocation has no operation identity")
                return await execute(
                    name,
                    {k: v for k, v in kwargs.items() if v is not None},
                    runtime.context,
                    runtime.tool_call_id,
                )

            return call

        tools.append(
            StructuredTool(
                name=action["name"],
                description=action["description"],
                args_schema=argument_schema(action),
                coroutine=adapter(action["name"]),
            )
        )
    return tools
