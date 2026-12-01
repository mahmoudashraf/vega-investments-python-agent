from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from vega_agent.app import create_app


def test_service_requires_both_transport_key_and_signed_grant(credentials):
    settings, _, _, token = credentials

    class Agent:
        async def aget_state(self, config):
            return SimpleNamespace(values={})

        async def ainvoke(self, *args, **kwargs):
            return {
                "structured_response": SimpleNamespace(
                    answer="What is your company name?", state="NEEDS_INPUT"
                )
            }

    with TestClient(create_app(settings, agent_factory=lambda *args: Agent())) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/docs").status_code == 404
        body = {"query": "Help", "run_id": str(uuid4())}
        assert client.post("/v1/runs", json=body).status_code == 403
        headers = {
            "X-VEGA-PYTHON-KEY": settings.service_key.get_secret_value(),
            "Authorization": "Bearer " + token,
        }
        assert client.post("/v1/runs", json=body, headers=headers).status_code == 200
        assert (
            client.post(
                "/v1/runs", json={**body, "applicationId": "foreign"}, headers=headers
            ).status_code
            == 422
        )
        assert client.post("/v1/cancel", headers=headers, json={"run_id": str(uuid4())}).json() == {
            "cancelRequested": True
        }


def test_cancel_before_registration_consumes_no_inference_and_does_not_block_a_new_goal(
    credentials,
):
    settings, _, _, token = credentials
    calls = []

    class Agent:
        async def aget_state(self, config):
            return SimpleNamespace(values={})

        async def ainvoke(self, *args, **kwargs):
            calls.append(True)
            return {"structured_response": SimpleNamespace(answer="Ready", state="COMPLETE")}

    headers = {
        "X-VEGA-PYTHON-KEY": settings.service_key.get_secret_value(),
        "Authorization": "Bearer " + token,
    }
    with TestClient(create_app(settings, agent_factory=lambda *args: Agent())) as client:
        run_id = str(uuid4())
        assert (
            client.post("/v1/cancel", headers=headers, json={"run_id": run_id}).status_code == 200
        )
        assert (
            client.post(
                "/v1/runs", headers=headers, json={"run_id": run_id, "query": "Save"}
            ).status_code
            == 409
        )
        assert calls == []
        assert (
            client.post(
                "/v1/runs", headers=headers, json={"run_id": str(uuid4()), "query": "Help"}
            ).status_code
            == 200
        )
        assert calls == [True]


def test_active_cancel_does_not_report_completion_after_the_model_returns(credentials):
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    settings, _, _, token = credentials
    started = Event()

    class Agent:
        async def aget_state(self, config):
            return SimpleNamespace(values={})

        async def ainvoke(self, *args, **kwargs):
            started.set()
            for _ in range(300):
                if kwargs["context"].cancelled.is_set():
                    break
                await asyncio.sleep(0.01)
            return {"structured_response": SimpleNamespace(answer="Completed", state="COMPLETE")}

    headers = {
        "X-VEGA-PYTHON-KEY": settings.service_key.get_secret_value(),
        "Authorization": "Bearer " + token,
    }
    with TestClient(create_app(settings, agent_factory=lambda *args: Agent())) as client:
        run_id = str(uuid4())
        with ThreadPoolExecutor(max_workers=1) as pool:
            running = pool.submit(
                client.post, "/v1/runs", headers=headers, json={"run_id": run_id, "query": "Save"}
            )
            assert started.wait(5)
            assert (
                client.post("/v1/cancel", headers=headers, json={"run_id": run_id}).status_code
                == 200
            )
            assert running.result(timeout=5).status_code == 409
