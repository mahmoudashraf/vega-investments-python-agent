import base64
from pathlib import Path

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="VEGA_PYTHON_", extra="ignore")

    service_key: SecretStr
    verify_key: str
    callback_origin: str
    issuer: str = "vega-demo-backend"
    model: str = "gpt-5.4-2026-03-05"
    api_key: SecretStr
    checkpoint_file: Path = Path("data/threads.sqlite")
    max_output_tokens: int = Field(default=2048, ge=256, le=8192)
    goal_seconds: int = Field(default=115, ge=10, le=180)
    max_model_calls: int = Field(default=40, ge=1, le=100)
    max_repairs: int = Field(default=12, ge=0, le=40)
    spending_cap_usd: float = Field(default=3, gt=0, le=50)
    input_usd_per_million: float = Field(default=2.5, gt=0)
    output_usd_per_million: float = Field(default=15, gt=0)
    allow_local_http: bool = False

    @field_validator("verify_key")
    @classmethod
    def decode_key(cls, value: str) -> str:
        return (
            value
            if value.startswith("-----BEGIN")
            else base64.b64decode(value, validate=True).decode()
        )

    @model_validator(mode="after")
    def validate_origin(self) -> "Settings":
        from urllib.parse import urlsplit

        origin = urlsplit(self.callback_origin)
        local = self.allow_local_http and origin.hostname in {"localhost", "127.0.0.1"}
        if (
            (origin.scheme != "https" and not (local and origin.scheme == "http"))
            or not origin.hostname
            or origin.username
            or origin.password
            or origin.path not in {"", "/"}
            or origin.query
            or origin.fragment
        ):
            raise ValueError("Use a fixed HTTPS callback origin; local HTTP must be explicit.")
        self.callback_origin = self.callback_origin.rstrip("/")
        if len(self.service_key.get_secret_value()) < 32:
            raise ValueError("Use a service credential with at least 32 characters.")
        return self
