import logging
import secrets

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)


class MailcowClient:
    def __init__(self, settings: Settings):
        self.base_url = settings.mailcow_url.rstrip("/")
        self.api_key = settings.mailcow_api_key
        self.domain = settings.mail_domain
        self.quota = settings.mailbox_quota
        self.active = "1" if settings.mailbox_active else "0"

    def _headers(self) -> dict:
        return {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def create_mailbox(self, username: str, display_name: str = "") -> dict:
        password = secrets.token_urlsafe(32)
        payload = {
            "active": self.active,
            "domain": self.domain,
            "local_part": username,
            "name": display_name or username,
            "password": password,
            "password2": password,
            "quota": str(self.quota),
            "force_pw_update": "0",
            "tls_enforce_in": "1",
            "tls_enforce_out": "1",
        }

        url = f"{self.base_url}/api/v1/add/mailbox"
        async with httpx.AsyncClient(verify=True, timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=self._headers())

        logger.info(
            "Mailcow create_mailbox %s@%s -> %d: %s",
            username, self.domain, response.status_code, response.text,
        )
        response.raise_for_status()
        return response.json()


    async def get_mailbox(self, username: str) -> dict | None:
        email = f"{username}@{self.domain}"
        url = f"{self.base_url}/api/v1/get/mailbox/{email}"

        async with httpx.AsyncClient(verify=True, timeout=30.0) as client:
            response = await client.get(url, headers=self._headers())

        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                return data[0]
        return None
