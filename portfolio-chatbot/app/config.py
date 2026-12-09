"""Central configuration."""
from __future__ import annotations
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    openai_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    vectorstore_dir: Path = ROOT / "data" / "vectorstore"
    raw_data_dir: Path = ROOT / "data" / "raw"
    retrieval_k: int = Field(default=3, ge=1, le=20)
    # Tuned on the real index: on-topic questions score ~0.21-0.53, off-topic ~0.10-0.16.
    score_threshold: float = Field(default=0.18, ge=0.0, le=1.0)
    chunk_size: int = Field(default=500, ge=100, le=2000)
    chunk_overlap: int = Field(default=50, ge=0, le=500)
    api_rate_limit: int = 20
    api_rate_window: int = 60
    website_base_url: str = "https://codewithshaez.vercel.app"
    website_max_pages: int = Field(default=40, ge=1, le=200)
    website_crawl_depth: int = Field(default=2, ge=1, le=5)
    website_timeout: int = Field(default=20, ge=5, le=120)
    # Comma-separated browser origins allowed to call the API (e.g. the portfolio site).
    cors_origins: str = "https://codewithshaez.vercel.app,http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

settings = Settings()
