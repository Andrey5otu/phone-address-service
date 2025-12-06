FROM python:3.12-slim

# ставим зависимости системы один раз
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# сначала зависимости, чтобы докер-слои кэшировались
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# потом исходники
COPY app ./app

# на проде обычно выносят конфиг в env, тут оставляю дефолт
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

# uvicorn как entrypoint, без лишней магии
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]