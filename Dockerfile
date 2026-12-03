
# --------------------------------------------------
# BASE IMAGE
# --------------------------------------------------

FROM python:3.12-slim

# --------------------------------------------------
# PYTHON ENVIRONMENT
# --------------------------------------------------

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

WORKDIR /app

# --------------------------------------------------
# CREATE NON-ROOT APPLICATION USER
# --------------------------------------------------

RUN groupadd --system appgroup && \
    useradd --system --gid appgroup --create-home appuser

# --------------------------------------------------
# INSTALL PYTHON DEPENDENCIES
# --------------------------------------------------

COPY requirements.txt .

RUN python -m pip install --upgrade pip && \
    python -m pip install -r requirements.txt

# --------------------------------------------------
# COPY APPLICATION
# --------------------------------------------------

COPY app ./app

# Create writable application storage directory.
RUN mkdir -p /app/data/uploads && \
    chown -R appuser:appgroup /app

# --------------------------------------------------
# SECURITY
# --------------------------------------------------

USER appuser

# --------------------------------------------------
# NETWORK
# --------------------------------------------------

EXPOSE 8000

# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

HEALTHCHECK --interval=30s \
    --timeout=3s \
    --start-period=10s \
    --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)" || exit 1

# --------------------------------------------------
# START APPLICATION
# --------------------------------------------------

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
