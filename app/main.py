from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.responses import JSONResponse

import redis.asyncio as redis

from .models import PhoneAddressCreate, AddressUpdate, PhoneAddressOut
from .redis_client import lifespan


# создаём FastAPI приложение
app = FastAPI(
    title="Phone-Address microservice",
    version="1.0.0",
    description="Простой сервис для хранения связок телефон-адрес в Redis.",
    lifespan=lifespan,
)


# маленький dependency, чтобы можно было потом переиспользовать в тестах
async def get_redis() -> redis.Redis:
    return app.state.redis


@app.get(
    "/addresses/{phone}",
    response_model=PhoneAddressOut,
    summary="Получить адрес по номеру телефона",
    responses={
        404: {"description": "Телефон не найден"},
    },
)
async def get_address(phone: str, r: redis.Redis = Depends(get_redis)):
    """
    1. Просмотр данных

    Цель: получить сохранённый адрес по номеру телефона.
    - Ищем в Redis по ключу = phone.
    - Если записи нет — 404.
    """
    address = await r.get(phone)
    if address is None:
        # не подменяю текст системными сообщениями, чтобы фронту было проще показывать пользователю
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Запись для указанного телефона не найдена",
        )

    return PhoneAddressOut(phone=phone, address=address)


@app.post(
    "/addresses",
    status_code=status.HTTP_201_CREATED,
    response_model=PhoneAddressOut,
    summary="Создать новую связку телефон-адрес",
    responses={
        201: {"description": "Создано успешно"},
        409: {"description": "Телефон уже существует"},
    },
)
async def create_address(payload: PhoneAddressCreate, r: redis.Redis = Depends(get_redis)):
    """
    2. Создание новой записи

    Поведение:
    - Если телефон уже существует — возвращаем 409 (Conflict).
      В ТЗ есть альтернатива с обновлением, но здесь намеренно разделяю create/update.
    - Если нет — создаём новую пару.
    """
    # exists возвращает 1/0, поэтому явно кастуем к bool для ясности
    exists = bool(await r.exists(payload.phone))
    if exists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Запись для указанного телефона уже существует",
        )

    await r.set(payload.phone, payload.address)

    return PhoneAddressOut(phone=payload.phone, address=payload.address)


@app.put(
    "/addresses/{phone}",
    response_model=PhoneAddressOut,
    summary="Обновить адрес по номеру телефона",
    responses={
        200: {"description": "Адрес обновлён"},
        404: {"description": "Телефон не найден"},
    },
)
async def update_address(
    phone: str,
    payload: AddressUpdate,
    r: redis.Redis = Depends(get_redis),
):
    """
    3. Обновление существующей записи

    - Если телефон существует — перезаписываем адрес.
    - Если нет — 404.
    """
    exists = bool(await r.exists(phone))
    if not exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Запись для указанного телефона не найдена",
        )

    await r.set(phone, payload.address)
    return PhoneAddressOut(phone=phone, address=payload.address)


@app.delete(
    "/addresses/{phone}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить связку телефон-адрес",
    responses={
        204: {"description": "Запись удалена"},
        404: {"description": "Запись не найдена"},
    },
)
async def delete_address(phone: str, r: redis.Redis = Depends(get_redis)):
    """
    4. Удаление записи (опционально)

    - Если запись существует и удалена — 204 без тела.
    - Если не найдена — 404.
    """
    # delete возвращает количество удалённых ключей
    deleted_count = await r.delete(phone)
    if deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Запись для указанного телефона не найдена",
        )

    # 204 без тела, FastAPI сам подставит статус из декоратора
    return JSONResponse(status_code=status.HTTP_204_NO_CONTENT, content=None)