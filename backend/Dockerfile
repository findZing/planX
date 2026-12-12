FROM python:3.12-slim

WORKDIR /app

ARG BACKEND_PORT
ARG UPLOAD_DIR

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    BACKEND_PORT=${BACKEND_PORT} \
    UPLOAD_DIR=${UPLOAD_DIR}

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE ${BACKEND_PORT}

CMD ["sh", "-c", "mkdir -p \"$UPLOAD_DIR\" && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port \"$BACKEND_PORT\""]
