FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    KAVACH_ENV=production

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        tesseract-ocr \
        tesseract-ocr-eng \
        tesseract-ocr-tam \
        tesseract-ocr-hin \
        tesseract-ocr-tel \
        tesseract-ocr-mal \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY kavach ./kavach
COPY rules ./rules
COPY alembic.ini ./alembic.ini
COPY alembic ./alembic

RUN useradd --create-home --shell /bin/bash kavach \
    && chown -R kavach:kavach /app

USER kavach

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

CMD ["uvicorn", "kavach.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
