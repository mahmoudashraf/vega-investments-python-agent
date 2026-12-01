from dataclasses import dataclass
from typing import Any

import jwt

from vega_agent.settings import Settings

TOOLS = frozenset(
    {
        "vega_read_application",
        "vega_read_documents",
        "vega_read_guidance",
        "vega_update_application",
        "vega_validate_application",
    }
)


@dataclass(frozen=True)
class Principal:
    subject: str
    session_id: str
    application_id: str
    thread_id: str


def verify_grant(token: str, settings: Settings) -> Principal:
    claims: dict[str, Any] = jwt.decode(
        token,
        settings.verify_key,
        algorithms=["EdDSA"],
        issuer=settings.issuer,
        audience="vega-python-agent",
        options={
            "require": [
                "sub",
                "sid",
                "applicationId",
                "threadId",
                "iat",
                "exp",
                "jti",
                "customerId",
                "tenantId",
                "deploymentId",
            ]
        },
    )
    # These claims bind a verified capability grant, not a model's interpretation.
    if (
        claims.get("engine") != "python"
        or claims["sub"] != f"vega:{claims['sid']}"
        or set(claims.get("tools", [])) != TOOLS
        or set(claims.get("scopes", [])) != {"vega:read", "vega:draft:write"}
        or not 0 < claims["exp"] - claims["iat"] <= 180
        or any(
            not isinstance(claims[k], str) or not claims[k]
            for k in ["sid", "applicationId", "threadId", "customerId", "tenantId", "deploymentId"]
        )
    ):
        raise jwt.InvalidTokenError("Invalid scoped grant")
    return Principal(claims["sub"], claims["sid"], claims["applicationId"], claims["threadId"])
