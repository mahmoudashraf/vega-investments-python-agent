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
        assert client.post("/v1/cancel", headers=headers).json() == {"cancelRequested": False}
