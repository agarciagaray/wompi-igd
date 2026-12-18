from __future__ import annotations

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_base_url: str = "http://127.0.0.1:8000"
    cors_origins: list[str] = [
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ]

    brevecredito_db_host: str = ""
    brevecredito_db_port: int = 4309
    brevecredito_db_name: str = ""
    brevecredito_db_user: str = ""
    brevecredito_db_password: SecretStr = SecretStr("")

    igd_db_host: str = ""
    igd_db_port: int = 3306
    igd_db_name: str = ""
    igd_db_user: str = ""
    igd_db_password: SecretStr = SecretStr("")

    wompi_public_key: str = ""
    wompi_integrity_secret: SecretStr = SecretStr("")
    wompi_events_secret: SecretStr = SecretStr("")
    wompi_checkout_url: str = "https://checkout.wompi.co/p/"

    @property
    def brevecredito_database_url(self) -> URL:
        return URL.create(
            "mysql+pymysql",
            username=self.brevecredito_db_user or None,
            password=self.brevecredito_db_password.get_secret_value() or None,
            host=self.brevecredito_db_host or None,
            port=self.brevecredito_db_port,
            database=self.brevecredito_db_name or None,
            query={"charset": "utf8mb4"},
        )

    @property
    def igd_database_url(self) -> URL:
        return URL.create(
            "mysql+pymysql",
            username=self.igd_db_user or None,
            password=self.igd_db_password.get_secret_value() or None,
            host=self.igd_db_host or None,
            port=self.igd_db_port,
            database=self.igd_db_name or None,
            query={"charset": "utf8mb4"},
        )
