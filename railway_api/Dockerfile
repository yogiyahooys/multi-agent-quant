FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY railway_api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY railway_api/app.py ./app.py
COPY railway_api/research ./research

EXPOSE 8080
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT:-8080}"]
