from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from redis.exceptions import ConnectionError as RedisConnectionError

from app.core.config import settings
from app.core.redis_client import get_async_redis_client, get_redis_client
from app.realtime.connection_manager import connection_manager

logger = logging.getLogger(__name__)

TRIP_CHANNEL_PREFIX = "trip:"


def publish_trip_location(
    *,
    trip_id: int,
    latitude: float,
    longitude: float,
    speed_kph: float | None,
    heading: float | None,
    recorded_at: datetime,
) -> None:
    payload = {
        "type": "gps_location",
        "trip_id": trip_id,
        "location": {
            "latitude": latitude,
            "longitude": longitude,
            "speed_kph": speed_kph,
            "heading": heading,
            "recorded_at": recorded_at.astimezone(ZoneInfo(settings.app_timezone)).isoformat(),
        },
    }
    try:
        get_redis_client().publish(f"{TRIP_CHANNEL_PREFIX}{trip_id}", json.dumps(payload))
    except RedisConnectionError:
        logger.warning("Redis is unavailable; GPS event for trip_id=%s was stored but not broadcast.", trip_id)
    except Exception:
        logger.exception("Unable to publish GPS event for trip_id=%s.", trip_id)


async def relay_trip_location_events(stop_event: asyncio.Event) -> None:
    redis_connection_reported = False
    while not stop_event.is_set():
        redis = get_async_redis_client()
        pubsub = redis.pubsub()
        try:
            await pubsub.psubscribe(f"{TRIP_CHANNEL_PREFIX}*")
            if redis_connection_reported:
                logger.info("Redis GPS event relay reconnected.")
                redis_connection_reported = False
            while not stop_event.is_set():
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if not message:
                    continue
                channel = message["channel"]
                payload = json.loads(message["data"])
                await connection_manager.broadcast_json(channel, payload)
        except asyncio.CancelledError:
            raise
        except RedisConnectionError:
            if not redis_connection_reported:
                logger.warning("Redis is unavailable at startup; GPS websocket relay will retry every 5 seconds.")
                redis_connection_reported = True
            await asyncio.sleep(5)
        except Exception:
            logger.exception("Redis GPS event relay stopped unexpectedly. Retrying in 5 seconds.")
            await asyncio.sleep(5)
        finally:
            await pubsub.close()
            await redis.close()
