from urllib.parse import quote

from celery import Celery

from app.core.config import Settings

settings = Settings()

broker_url = (
    f"redis://:{quote(settings.redis_password, safe='')}"
    f"@{settings.redis_host}:{settings.redis_port}/0"
)

celery_app = Celery(
    "asset_manager",
    broker=broker_url,
    include=["app.tasks"],
)