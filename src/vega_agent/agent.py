import json
from typing import Any, Literal

from langchain.agents import create_agent
from langchain.agents.middleware import wrap_model_call, wrap_tool_call
from langchain.agents.structured_output import ToolStrategy
from langchain_core.messages import ToolMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from vega_agent.settings import Settings
from vega_agent.tools import CONTRACT, GoalStopped, RunContext, build_tools


class AgentAnswer(BaseModel):
    answer: str = Field(min_length=1, description="Clear applicant-facing outcome or question")
    state: Literal["COMPLETE", "NEEDS_INPUT"] = Field(
        description="NEEDS_INPUT only when an unavailable fact or user decision is genuinely needed"
    )


async def fresh_turn_messages(agent: Any, config: dict[str, Any], query: str) -> list[Any]:
    state = await agent.aget_state(config)
    messages = state.values.get("messages", [])
    answered = {getattr(m, "tool_call_id", None) for m in messages if isinstance(m, ToolMessage)}
    pending = [
        call
        for message in messages
        for call in getattr(message, "tool_calls", [])
        if call["id"] not in answered
    ]
    # Close only interrupted provider protocol; never execute or resume an old tool here.
    closed = [
        ToolMessage(
            tool_call_id=call["id"],
            status="error",
            content="The previous goal stopped before this tool returned a result. Its outcome is "
            "unknown here. Inspect current saved state before proposing more work; do not "
            "replay an executed or uncertain write.",
        )
        for call in pending
    ]
    return [*closed, {"role": "user", "content": query}]


@wrap_model_call
async def measure_model(request: Any, handler: Any) -> Any:
    context: RunContext = request.runtime.context
    context.check()
    if context.model_calls >= context.max_calls:
        raise GoalStopped("The model-call allowance was reached; saved writes are retained")
    context.model_calls += 1
    call_id = f"{context.run_id}:{context.model_calls}"
    # UTF-8 bytes plus the full tool contract deliberately over-reserve input tokens.
    prompt_size = (
        sum(len(str(m).encode()) for m in request.messages)
        + len(json.dumps(CONTRACT).encode())
        + 4000
    )
    if prompt_size > 200000:
        raise GoalStopped("Conversation context limit reached; start a new demo session")
    reservation = (
        prompt_size * context.input_rate + context.max_output_tokens * context.output_rate
    ) / 1_000_000
    if context.ledger and not context.ledger.reserve(call_id, reservation):
        raise GoalStopped("The configured AI spending allowance is exhausted")
    response = await handler(request)
    input_tokens = output_tokens = 0
    for message in response.result:
        usage = getattr(message, "usage_metadata", None) or {}
        context.input_tokens += usage.get("input_tokens", 0)
        context.output_tokens += usage.get("output_tokens", 0)
        input_tokens += usage.get("input_tokens", 0)
        output_tokens += usage.get("output_tokens", 0)
    if context.ledger and input_tokens:
        context.ledger.settle(
            call_id,
            (input_tokens * context.input_rate + output_tokens * context.output_rate) / 1_000_000,
        )
    return response


@wrap_tool_call
async def repair_arguments(request: Any, handler: Any) -> Any:
    context: RunContext = request.runtime.context
    context.check()
    try:
        result = await handler(request)
        if isinstance(result, ToolMessage) and result.status == "error":
            context.repairs += 1
            if context.repairs > context.max_repairs:
                raise GoalStopped("The validation-repair allowance was reached")
        return result
    except (TypeError, ValueError) as exc:
        context.repairs += 1
        if context.repairs > context.max_repairs:
            raise GoalStopped("The validation-repair allowance was reached") from exc
        return ToolMessage(
            content=f"Arguments failed validation: {exc}. Correct them using the "
            "capability contract and known facts; do not invent values.",
            tool_call_id=request.tool_call["id"],
            status="error",
        )


def build_agent(settings: Settings, checkpointer: Any, model: Any = None) -> Any:
    llm = model or ChatOpenAI(
        model=settings.model,
        api_key=settings.api_key,
        max_completion_tokens=settings.max_output_tokens,
        timeout=45,
        max_retries=0,
    )
    return create_agent(
        llm,
        build_tools(),
        system_prompt=CONTRACT["instructions"],
        middleware=[measure_model, repair_arguments],
        context_schema=RunContext,
        checkpointer=checkpointer,
        response_format=ToolStrategy(AgentAnswer, handle_errors=True),
        name="vega_python_application_assistant",
    )
