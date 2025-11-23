"""Configuration management using pydantic-settings"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )

    # eBay API Configuration
    ebay_app_id: str = ""
    ebay_cert_id: str = ""
    ebay_dev_id: str = ""
    ebay_environment: Literal["SANDBOX", "PRODUCTION"] = "SANDBOX"
    ebay_marketplace: str = "EBAY_US"
    ebay_oauth_token: str = ""

    # Database
    database_url: str = "sqlite:///./ebay_automation.db"

    # Web API
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Scheduler
    enable_scheduler: bool = True
    update_schedule: str = "0 2 * * *"  # 2 AM daily
    relist_schedule: str = "0 3 * * *"  # 3 AM daily

    # Logging
    log_level: str = "INFO"

    @property
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.ebay_environment == "PRODUCTION"

    @property
    def has_ebay_credentials(self) -> bool:
        """Check if eBay credentials are configured"""
        return bool(self.ebay_app_id and self.ebay_cert_id and self.ebay_dev_id)


# Global settings instance
settings = Settings()
