from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent
ENV_PATH = PROJECT_ROOT / ".env"

DEFAULT_CHAT_MODEL = "gpt-4.1-mini"
DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"


def load_project_env() -> None:

    load_dotenv(ENV_PATH, override=True)


def get_chat_model_name() -> str:
    load_project_env()
    return os.getenv("OPENAI_MODEL", DEFAULT_CHAT_MODEL)


def get_embedding_model_name() -> str:
    load_project_env()
    return os.getenv("OPENAI_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
