from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    database_url: str = "sqlite:///./ghostpaper.db"
    jwt_secret: str = "development-only-change-this-secret"
    paper_encryption_key: str = ""
    access_token_minutes: int = 60
    cors_origins: str = "http://localhost:5173"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
settings=Settings()
