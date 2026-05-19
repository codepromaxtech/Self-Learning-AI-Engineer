import os
from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).parent


class Settings(BaseSettings):
    # Local LLM via Ollama — no external API key needed
    ollama_url: str = "http://localhost:11434"
    ai_model: str = "qwen2.5-coder:7b"  # Self-hosted, fully local

    monitor_host: str = "0.0.0.0"
    monitor_port: int = 8080

    database_url: str = f"sqlite+aiosqlite:///{BASE_DIR}/data/ai_engineer.db"
    secret_key: str = "dev-secret-key"

    auto_advance_phases: bool = False
    require_hitl: bool = True

    # Web search settings
    search_results_per_query: int = 6
    pages_to_fetch_per_query: int = 2

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
