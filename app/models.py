from pydantic import BaseModel, Field


class PhoneAddressCreate(BaseModel):
    """Модель для создания новой связки телефон-адрес."""

    # валидацию не использую для простоты написания кода сейчас
    phone: str = Field(..., description="Номер телефона клиента")
    address: str = Field(..., description="Адрес клиента")


class AddressUpdate(BaseModel):
    """Модель для обновления только адреса."""

    address: str = Field(..., description="Новый адрес клиента")


class PhoneAddressOut(BaseModel):
    """Ответ наружу — что хранится по данному телефону."""

    phone: str
    address: str