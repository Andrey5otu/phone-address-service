import os
from contextlib import asynccontextmanager

import redis.asyncio as redis
from fastapi import FastAPI


# отдельная функция-конфиг, чтобы не размазывать хардкод по коду
def get_redis_settings() -> dict:
    return {
        "host": os.getenv("REDIS_HOST", "redis"),  # в docker-compose сервис так и называется
        "port": int(os.getenv("REDIS_PORT", "6379")),
        "db": int(os.getenv("REDIS_DB", "0")),
        # decode_responses=True чтобы сразу работать со строками, а не байтами
        "decode_responses": True,
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Жизненный цикл приложения:
    - на старте поднимаем подключение к Redis и кладём в app.state
    - на остановке аккуратно его закрываем
    """
    settings = get_redis_settings()
    redis_client = redis.Redis(**settings)

    # легкая проверка, что Redis вообще жив, иначе сразу упадём
    try:
        await redis_client.ping()
    except Exception as e:
        # в реальном сервисе тут можно повесить логгер, алерт и т.д.
        raise RuntimeError(f"Не удалось подключиться к Redis: {e}")

    app.state.redis = redis_client
    try:
        yield
    finally:
        await redis_client.aclose()