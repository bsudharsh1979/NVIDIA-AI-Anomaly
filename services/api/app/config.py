from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / ".env"), extra="ignore")

    database_url: str = f"sqlite:///{ROOT / 'data' / 'academy.db'}"
    course_materials_dir: Path = ROOT / "course-materials"
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1"
    openai_base_url: str = "https://api.openai.com/v1"
    nim_base_url: str = ""
    nvidia_api_key: str = ""
    nvidia_nim_model: str = "meta/llama-3.1-8b-instruct"
    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = ""
    sarvam_api_key: str = ""
    perplexity_api_key: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = ""
    omniverse_bridge_url: str = "ws://localhost:8765"
    nvcf_api_key: str = ""
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    demo_mode: bool = True
    default_tutor_provider: str = "demo"


settings = Settings()
