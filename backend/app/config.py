from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "AI Video Studio"
    database_url: str = "sqlite:///./studio.db"
    cors_origins: str = "http://localhost:5173"
    storage_dir: str = "./storage"
    max_upload_mb: int = 500
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def storage_path(self) -> Path:
        path = Path(self.storage_dir).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

settings = Settings()
