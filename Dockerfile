FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY packages packages
COPY services services
COPY apps/web apps/web
COPY tests/fixtures tests/fixtures

RUN pip install --no-cache-dir uv==0.11.2 \
    && uv sync --frozen --no-dev

EXPOSE 8000
CMD ["uv", "run", "--no-dev", "uvicorn", "concordia_api.main:app", "--host", "127.0.0.1", "--port", "8000"]
