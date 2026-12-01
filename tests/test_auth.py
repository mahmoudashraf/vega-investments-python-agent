import jwt
import pytest

from vega_agent.auth import verify_grant


def test_valid_grant(credentials):
    settings, _, _, token = credentials
    assert verify_grant(token, settings).session_id == "session-one"


@pytest.mark.parametrize(
    "change",
    [
        {"sub": "vega:someone-else"},
        {"exp": 1},
        {"iat": 1},
        {"aud": "other"},
        {"iss": "other"},
        {"engine": "java"},
        {"tools": ["vega_update_application"]},
        {"scopes": ["vega:read"]},
        {"applicationId": ""},
        {"threadId": ""},
    ],
)
def test_rejects_changed_authority(credentials, change):
    settings, key, claims, _ = credentials
    with pytest.raises(jwt.InvalidTokenError):
        verify_grant(jwt.encode({**claims, **change}, key, algorithm="EdDSA"), settings)


def test_rejects_algorithm_confusion(credentials):
    settings, _, claims, _ = credentials
    token = jwt.encode(claims, "unrelated-" * 8, algorithm="HS256")
    with pytest.raises(jwt.InvalidTokenError):
        verify_grant(token, settings)
