FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

ARG ORCH_DATABASE_URL=sqlite:///./data.db
ENV ORCH_DATABASE_URL=${ORCH_DATABASE_URL}

RUN apt-get update && apt-get install -y --no-install-recommends make && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

ENV HF_HOME=/usr/local/hf_cache
ENV TRANSFORMERS_CACHE=/usr/local/hf_cache

# Warm up the zero-shot pipeline so first run is instant
RUN python -c "from transformers import pipeline; pipeline('zero-shot-classification', model='valhalla/distilbart-mnli-12-1', device=-1); print('Hugging Face zero-shot model cached.')"

COPY . .

EXPOSE 8000
CMD alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000
