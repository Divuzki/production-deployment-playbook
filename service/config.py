import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    """Config comes from the environment, never from code.

    The same image runs in staging and production; only these values
    change. Defaults are safe for local development only.
    """

    host: str = "0.0.0.0"
    port: int = 8000
    environment: str = "local"
    version: str = "dev"
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            host=os.environ.get("HOST", cls.host),
            port=int(os.environ.get("PORT", cls.port)),
            environment=os.environ.get("ENVIRONMENT", cls.environment),
            version=os.environ.get("APP_VERSION", cls.version),
            log_level=os.environ.get("LOG_LEVEL", cls.log_level),
        )
