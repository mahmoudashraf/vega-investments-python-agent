import asyncio
import hmac
import logging
import time
from contextlib import asynccontextmanager
from typing import Any
from uuid import UUID

import httpx
import jwt
from fastapi import FastAPI, Header, HTTPException
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from pydantic import BaseModel, ConfigDict, Field

from vega_agent.agent import build_agent, fresh_turn_messages
from vega_agent.auth import verify_grant
from vega_agent.budget import UsageLedger
from vega_agent.settings import Settings
from vega_agent.tools import AuthorizationDenied, GoalStopped, RunContext

logger = logging.getLogger(__name__)


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=8000)
    run_id: UUID


class CancelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    run_id: UUID


def create_app(
    settings: Settings | None = None,
    agent_factory: Any = build_agent,
    transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    settings = settings or Settings()  # type: ignore[call-arg]  # Loaded from the environment.
    active: dict[str, RunContext] = {}
    cancelled_runs: dict[tuple[str, str], float] = {}

    def prune_cancellations() -> None:
        for key in [key for key, expiry in cancelled_runs.items() if expiry <= time.monotonic()]:
            cancelled_runs.pop(key, None)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> Any:
        settings.checkpoint_file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        ledger = UsageLedger(
            settings.checkpoint_file.with_name("usage.sqlite"), settings.spending_cap_usd
        )
        async with AsyncSqliteSaver.from_conn_string(str(settings.checkpoint_file)) as saver:
            async with httpx.AsyncClient(
                base_url=settings.callback_origin,
                transport=transport,
                timeout=20,
                follow_redirects=False,
            ) as client:
                app.state.agent = agent_factory(settings, saver)
                app.state.client = client
                app.state.ledger = ledger
                yield
                for context in active.values():
                    context.cancelled.set()
        ledger.close()

    app = FastAPI(
        title="Vega Python AI", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan
    )

    def authorize(key: str | None, authorization: str | None) -> tuple[Any, str]:
        if not key or not hmac.compare_digest(key, settings.service_key.get_secret_value()):
            raise HTTPException(403, "Service authorization required")
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(403, "Scoped grant required")
        token = authorization[7:]
        try:
            return verify_grant(token, settings), token
        except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as exc:
            raise HTTPException(403, "Scoped grant rejected") from exc

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {"status": "UP", "service": "vega-python-agent", "engine": "LangGraph"}

    @app.post("/v1/runs")
    async def run(
        body: RunRequest,
        authorization: str | None = Header(default=None),
        x_vega_python_key: str | None = Header(default=None),
    ) -> dict[str, Any]:
        principal, grant = authorize(x_vega_python_key, authorization)
        prune_cancellations()
        if (principal.thread_id, str(body.run_id)) in cancelled_runs:
            raise HTTPException(409, "This goal was cancelled before execution")
        if principal.thread_id in active or len(active) >= 2:
            raise HTTPException(409, "An AI goal is already running")
        context = RunContext(
            principal,
            grant,
            settings.service_key.get_secret_value(),
            app.state.client,
            str(body.run_id),
            time.monotonic() + settings.goal_seconds,
            settings.max_model_calls,
            settings.max_repairs,
        )
        active[principal.thread_id] = context
        context.ledger = app.state.ledger
        context.input_rate = settings.input_usd_per_million
        context.output_rate = settings.output_usd_per_million
        context.max_output_tokens = settings.max_output_tokens
        try:
            async with asyncio.timeout(settings.goal_seconds):
                config = {
                    "configurable": {"thread_id": principal.thread_id},
                    "recursion_limit": settings.max_model_calls * 4 + 10,
                }
                messages = await fresh_turn_messages(app.state.agent, config, body.query)
                result = await app.state.agent.ainvoke(
                    {"messages": messages},
                    config=config,
                    context=context,
                )
                context.check()
            answer = result.get("structured_response")
            if answer is None:
                raise GoalStopped(
                    "No usable final answer; check actual saved state before retrying"
                )
            return {
                "success": True,
                "answer": answer.answer,
                "execution": {
                    "mode": "AUTONOMOUS",
                    "engine": "PYTHON_LANGGRAPH",
                    "state": answer.state,
                    "steps": len(context.tool_steps),
                    "modelCalls": context.model_calls,
                    "repairs": context.repairs,
                    "inputTokens": context.input_tokens,
                    "outputTokens": context.output_tokens,
                },
                "effects": context.tool_steps,
                "runId": str(body.run_id),
            }
        except AuthorizationDenied as exc:
            raise HTTPException(403, str(exc)) from exc
        except (GoalStopped, TimeoutError) as exc:
            raise HTTPException(
                409, str(exc) or "Goal deadline reached; saved writes retained"
            ) from exc
        except Exception as exc:
            # Never log provider payloads, prompts, grants or customer documents.
            logger.error("Agent goal failed: %s", type(exc).__name__)
            raise HTTPException(
                502, "AI request failed. Check saved state before retrying."
            ) from exc
        finally:
            active.pop(principal.thread_id, None)

    @app.post("/v1/cancel")
    async def cancel(
        body: CancelRequest,
        authorization: str | None = Header(default=None),
        x_vega_python_key: str | None = Header(default=None),
    ) -> dict[str, bool]:
        principal, _ = authorize(x_vega_python_key, authorization)
        prune_cancellations()
        # A short-lived in-memory marker closes cancellation-before-registration.
        cancelled_runs[(principal.thread_id, str(body.run_id))] = time.monotonic() + 180
        context = active.get(principal.thread_id)
        if context and context.run_id == str(body.run_id):
            context.cancelled.set()
        return {"cancelRequested": True}

    return app


def serve() -> None:
    import uvicorn

    uvicorn.run(
        "vega_agent.app:create_app",
        factory=True,
        host="0.0.0.0",
        port=8080,
        access_log=False,
        workers=1,
    )


if __name__ == "__main__":
    serve()
