from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # eBay
    ebay_app_id: str = ""
    ebay_dev_id: str = ""
    ebay_cert_id: str = ""
    ebay_user_token: str = ""
    ebay_sandbox: bool = True  # flip to False for production

    # Facebook
    facebook_email: str = ""
    facebook_password: str = ""

    # Mercari
    mercari_email: str = ""
    mercari_password: str = ""

    # App
    upload_dir: Path = BASE_DIR / "uploads"
    database_url: str = f"sqlite+aiosqlite:///{BASE_DIR}/listings.db"
    host: str = "0.0.0.0"
    port: int = 8000

    class Config:
        env_file = str(BASE_DIR / ".env")
        env_file_encoding = "utf-8"


settings = Settings()
settings.upload_dir.mkdir(parents=True, exist_ok=True)
