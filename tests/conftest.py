import time
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from vega_agent.settings import Settings


@pytest.fixture
def credentials(tmp_path):
    key = Ed25519PrivateKey.generate()
    public = (
        key.public_key()
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        .decode()
    )
    settings = Settings(
        service_key="service-" + "x" * 32,
        verify_key=public,
        callback_origin="https://business.example.test",
        api_key="test-not-a-key",
        checkpoint_file=tmp_path / "threads.sqlite",
    )
    now = int(time.time())
    claims = {
        "sub": "vega:session-one",
        "sid": "session-one",
        "applicationId": "app-one",
        "threadId": "thread-one",
        "customerId": "customer-one",
        "tenantId": "tenant-one",
        "deploymentId": "dep-one",
        "engine": "python",
        "iss": "vega-demo-backend",
        "aud": ["vega-python-agent", "vega-business-callback"],
        "iat": now,
        "exp": now + 180,
        "jti": str(uuid4()),
        "tools": [
            "vega_read_application",
            "vega_read_documents",
            "vega_read_guidance",
            "vega_update_application",
            "vega_validate_application",
        ],
        "scopes": ["vega:read", "vega:draft:write"],
    }
    return settings, key, claims, jwt.encode(claims, key, algorithm="EdDSA")
