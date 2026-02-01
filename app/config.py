from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mailcow_url: str
    mailcow_api_key: str
    mail_domain: str
    mailbox_quota: int = 1024
    mailbox_active: bool = True
    webhook_secret: str = ""
    log_level: str = "INFO"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}
