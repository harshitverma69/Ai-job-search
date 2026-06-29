FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY core ./core
COPY agents ./agents
COPY services ./services
COPY apps/api ./apps/api
COPY infra ./infra
RUN pip install --no-cache-dir -e ".[dev]" 2>/dev/null || pip install fastapi uvicorn pydantic pydantic-settings structlog sqlalchemy asyncpg
ENV PYTHONPATH=/app
EXPOSE 8000
CMD ["uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
