"""Settings: loads the API key from .env and names the AI model."""
import os
from pathlib import Path

from dotenv import load_dotenv

try:  # use the computer's own certificates (needed behind some antivirus and office networks)
    import truststore

    truststore.inject_into_ssl()
except ImportError:
    pass

load_dotenv(Path(__file__).resolve().parent / ".env")

LLM_MODEL = os.getenv("LLM_MODEL", "qwen/qwen3.8-27b")
LLM_TEMPERATURE = 0
LLM_REASONING_EFFORT = "none"
