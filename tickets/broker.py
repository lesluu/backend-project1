import json
import os

import redis

_redis = None
STREAM = "ticket_events"


def _client():
    global _redis
    if _redis is None:
        _redis = redis.Redis.from_url(os.environ["REDIS_URL"])
    return _redis


def publish_event(event_type: str, payload: dict):
    """Публикует событие в Redis Stream. Не роняет API, если брокер недоступен."""
    try:
        _client().xadd(
            STREAM,
            {"type": event_type, "data": json.dumps(payload, ensure_ascii=False)},
        )
    except Exception:
        pass