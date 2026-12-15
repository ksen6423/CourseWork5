import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def send_telegram_message(chat_id: int, text: str) -> bool:
    if not settings.TELEGRAM_TOKEN or chat_id is None:
        logger.warning("Telegram не настроен или chat_id отсутствует")
        return False
    url = f"{settings.TELEGRAM_API_URL}/sendMessage"
    try:
        r = requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=10)
        r.raise_for_status()
        return True
    except requests.RequestException as e:
        logger.error("Ошибка Telegram: %s", e)
        return False
