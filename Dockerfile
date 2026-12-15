FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system --gid 10001 app \
    && useradd --uid 10001 --gid app --home-dir /app --no-create-home --no-log-init --shell /usr/sbin/nologin app

COPY . .
RUN mkdir -p /app/static/uploads/vehiculos && chown -R app:app /app/static/uploads

USER app
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
