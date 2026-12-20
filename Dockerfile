FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=bil.settings

RUN apt-get update && apt-get install -y --no-install-recommends \
        libpq5 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements/ requirements/
RUN pip install --no-cache-dir -r requirements/prod.txt

COPY . .

# local_certs holds the RSA keypair for field-in-transit encryption
# (api/utils.py encrypt_message/decrypt_message) -- never baked into the
# image; mount the real keys over this directory at deploy time (see
# docker-compose.yml). media/staticfiles stay local-dir placeholders only:
# production serves both from Cloudflare R2 (bil/settings.py STORAGES).
RUN mkdir -p local_certs media staticfiles logs \
    && useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["gunicorn", "bil.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120"]
