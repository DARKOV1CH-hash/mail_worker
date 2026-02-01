import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request

from app.config import Settings
from app.mailcow import MailcowClient
from app.webhook import parse_webhook, verify_webhook_token

settings = Settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

mailcow = MailcowClient(settings)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Mail service worker starting — domain=%s mailcow=%s",
                settings.mail_domain, settings.mailcow_url)
    yield
    logger.info("Mail service worker shutting down")


app = FastAPI(title="Authentik-Mailcow Webhook Worker", version="1.0.0", lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/webhook")
async def webhook_handler(request: Request):
    auth_header = request.headers.get("Authorization", "")
    if not verify_webhook_token(auth_header, settings.webhook_secret):
        logger.warning("Webhook auth failed from %s", request.client.host)
        raise HTTPException(status_code=401, detail="Unauthorized")

    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    logger.info("Received webhook: %s", payload)

    try:
        action, username = parse_webhook(payload)
    except ValueError as e:
        logger.info("Webhook ignored: %s", e)
        return {"status": "ignored", "reason": str(e)}

    try:
        if action == "model_created":
            existing = await mailcow.get_mailbox(username)
            if existing:
                logger.info("Mailbox %s@%s already exists, skipping",
                            username, settings.mail_domain)
                return {"status": "skipped", "reason": "mailbox already exists"}

            display_name = payload.get("name", username)
            result = await mailcow.create_mailbox(username, display_name)
            logger.info("Created mailbox for %s: %s", username, result)
            return {"status": "created", "mailbox": f"{username}@{settings.mail_domain}"}

    except Exception as e:
        logger.error("Mailcow API error for %s/%s: %s", action, username, e)
        raise HTTPException(status_code=502, detail=f"Mailcow API error: {e}")
