import json
import time
from typing import Any

import httpx
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.checkpoint.memory import InMemorySaver

from vega_agent.agent import build_agent, fresh_turn_messages
from vega_agent.auth import verify_grant
from vega_agent.tools import RunContext


class ScriptedModel(BaseChatModel):
    responses: list[AIMessage]
    index: int = 0

    @property
    def _llm_type(self) -> str:
        return "scripted-test"

    def bind_tools(self, tools: Any, **kwargs: Any) -> Any:
        return self

    def _generate(
        self, messages: Any, stop: Any = None, run_manager: Any = None, **kwargs: Any
    ) -> ChatResult:
        response = self.responses[self.index]
        self.index += 1
        return ChatResult(generations=[ChatGeneration(message=response)])


def tool(name, args, identifier):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": identifier}])


async def test_native_agent_reads_repairs_saves_and_resumes(credentials):
    settings, _, _, token = credentials
    model = ScriptedModel(
        responses=[
            tool("vega_read_application", {}, "read1"),
            tool("vega_update_application", {"currency": "invalid"}, "write1"),
            tool("vega_update_application", {"currency": "GBP"}, "write2"),
            tool(
                "AgentAnswer",
                {"answer": "Currency saved. What is your commitment?", "state": "NEEDS_INPUT"},
                "answer1",
            ),
            tool("vega_update_application", {"commitmentAmount": "10000"}, "write3"),
            tool(
                "AgentAnswer", {"answer": "Saved your commitment.", "state": "COMPLETE"}, "answer2"
            ),
        ]
    )
    saved = {}
    requests = []

    def handler(req):
        body = json.loads(req.content)
        requests.append(body)
        assert req.headers["Authorization"] == "Bearer " + token
        if body["params"].get("currency") == "invalid":
            return httpx.Response(400, json={"error": "Choose GBP, EUR or USD"})
        saved.update(body["params"])
        return httpx.Response(
            200,
            json={
                "success": True,
                "data": {"application": saved, "receiptId": "receipt" if body["params"] else None},
            },
        )

    saver = InMemorySaver()
    agent = build_agent(settings, saver, model)
    async with httpx.AsyncClient(
        base_url=settings.callback_origin, transport=httpx.MockTransport(handler)
    ) as client:
        ctx = RunContext(
            verify_grant(token, settings),
            token,
            "service",
            client,
            "run-one",
            time.monotonic() + 20,
        )
        config = {"configurable": {"thread_id": "thread-one"}}
        first = await agent.ainvoke(
            {"messages": [{"role": "user", "content": "Prepare my draft"}]},
            config=config,
            context=ctx,
        )
        assert first["structured_response"].state == "NEEDS_INPUT"
        assert saved == {"currency": "GBP"}
        assert ctx.repairs == 1
        assert ctx.model_calls == 4
        ctx.run_id = "run-two"
        second = await agent.ainvoke(
            {"messages": [{"role": "user", "content": "10000"}]}, config=config, context=ctx
        )
        assert second["structured_response"].state == "COMPLETE"
        assert saved["commitmentAmount"] == "10000"
        state = await agent.aget_state(config)
        assert token not in str(state.values)
        assert "service_key" not in str(state.values)
        assert len(state.values["messages"]) >= 10


async def test_interrupted_tool_protocol_is_closed_without_replaying_a_write():
    from types import SimpleNamespace

    class Agent:
        async def aget_state(self, config):
            return SimpleNamespace(
                values={
                    "messages": [
                        tool("vega_update_application", {"currency": "GBP"}, "uncertain-write")
                    ]
                }
            )

    messages = await fresh_turn_messages(Agent(), {}, "What is saved?")
    assert len(messages) == 2
    assert isinstance(messages[0], ToolMessage)
    assert messages[0].tool_call_id == "uncertain-write"
    assert messages[0].status == "error"
    assert messages[1] == {"role": "user", "content": "What is saved?"}
