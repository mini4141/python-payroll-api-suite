# One image for payroll, invoicing, search, bff and the migrate job (the command picks the service).
FROM python:3.12.12-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.10.3 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project && rm -rf /root/.cache
COPY . .
RUN useradd -r -u 10001 app
USER 10001
EXPOSE 8000 50051
CMD ["uvicorn", "payroll.main:app", "--host", "0.0.0.0", "--port", "8000"]
