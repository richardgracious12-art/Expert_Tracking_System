from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


# Resolve the backend environment file from this module, not from the shell's
# current working directory. This keeps VS Code, pytest, and uvicorn consistent.
BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    SUPABASE_URL: str = ""
    # Accepts a modern sb_publishable_ key or the legacy anon JWT key.
    # Never put an sb_secret_ or service_role key in this variable.
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    DATABASE_URL: str = "sqlite:///./smartspend.db"
    SECRET_KEY: str = "LOCAL-ONLY-CHANGE-ME-32-CHARACTERS-MINIMUM"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    APP_ENV: str = "development"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    PASSWORD_RESET_REDIRECT_URL: str = "http://localhost:5173/reset-password"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    RATE_LIMIT_REQUESTS: int = 120
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    REDIS_URL: str = ""
    RATE_LIMIT_BACKEND: str = "memory"
    LOGIN_ACCOUNT_LIMIT: int = 5
    LOGIN_NETWORK_LIMIT: int = 20
    LOGIN_WINDOW_SECONDS: int = 900
    LOGIN_BASE_COOLDOWN_SECONDS: int = 2
    LOGIN_MAX_COOLDOWN_SECONDS: int = 300
    # Explicitly permit the process-local limiter on single-instance deployments.
    ALLOW_IN_MEMORY_RATE_LIMIT: bool = False
    SENTRY_DSN: str = ""
    LOG_LEVEL: str = "INFO"


settings = Settings()
