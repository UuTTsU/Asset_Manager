from typing import Awaitable

from redis import Redis
from app.core.config import Settings

settings = Settings()

redis_client = Redis(
    host=settings.redis_host,
    password=settings.redis_password,
    port=settings.redis_port,
    db=0,
    decode_responses=True)


def get_next_asset_id() -> int |  Awaitable[int]:
    counter= redis_client.incr('asset_id')
    return counter

