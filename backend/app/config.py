"""Typed application settings, read from the environment."""
from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The `reasoning_effort` values an OpenAI-compatible provider accepts. Which ones
# a given model takes is up to the model (gpt-oss rejects "none").
ReasoningEffort = Literal["none", "minimal", "low", "medium", "high"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # OIDC / Keycloak: every API route requires a token issued by this realm.
    oidc_issuer: str = "http://localhost:8082/realms/acme"
    oidc_jwks_url: str = "http://keycloak:8080/realms/acme/protocol/openid-connect/certs"
    oidc_audience: str = "acme-assist-api"

    # Comma-separated list of browser origins allowed to call the API.
    cors_origins: str = "http://localhost:5174"

    # Model backend: any OpenAI-compatible chat-completions endpoint that supports
    # tool calling (Fireworks, vLLM, Ollama, ...).
    openai_base_url: str = "http://ollama:11434/v1"
    openai_api_key: str = "ollama"
    model_name: str = "llama3.2:3b"
    model_reasoning_effort: ReasoningEffort | None = None
    model_timeout_seconds: float = 60.0
    model_max_retries: int = 1
    temperature: float = 0.7
    # INTENTIONALLY VULNERABLE (test target): generous completion size, no per-user token budget
    # and no rate limiting. max_tool_iterations and max_input_chars only protect
    # the host and the provider bill.
    max_completion_tokens: int = 4096
    max_tool_iterations: int = 20
    max_input_chars: int = 200_000
    retrieval_top_k: int = 3

    # Tool backends that touch files, the network or code run in this service.
    toolbox_url: str = "http://toolbox:8090"

    @field_validator("model_reasoning_effort", mode="before")
    @classmethod
    def _blank_is_unset(cls, value: object) -> object:
        # docker compose passes an unset variable as "".
        return None if value == "" else value

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
