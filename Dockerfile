FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
RUN uv sync --frozen --no-dev

EXPOSE 8000 8501

CMD ["sh", "-c", ".venv/bin/uvicorn chatappfullstack.BackEnd.app:app --host 0.0.0.0 --port 8000 & exec .venv/bin/streamlit run src/chatappfullstack/FrontEnd/index.py --server.address=0.0.0.0 --server.port=8501"]