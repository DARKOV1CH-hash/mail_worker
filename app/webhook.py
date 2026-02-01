import hmac
import logging

logger = logging.getLogger(__name__)


def verify_webhook_token(provided: str, expected: str) -> bool:
    if not expected:
        logger.warning("No webhook secret configured, skipping verification")
        return True
    return hmac.compare_digest(provided, f"Bearer {expected}")


def parse_webhook(payload: dict) -> tuple[str, str]:
    action = payload.get("action")
    if action not in ("model_created", "model_deleted"):
        raise ValueError(f"Ignoring action: {action}")

    model_name = payload.get("model_name")
    app = payload.get("app")
    if model_name != "user" or app != "authentik_core":
        raise ValueError(f"Ignoring non-user model: {app}.{model_name}")

    username = payload.get("username")
    if not username:
        username = payload.get("name")

    if not username:
        raise ValueError("Could not determine username from webhook payload")

    return (action, username)
