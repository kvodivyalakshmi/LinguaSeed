FROM node:24.15.0-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --include=dev --no-audit --no-fund
COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src/ ./src/
COPY frontend/public/language-seed.png ./public/
ENV VITE_DEMO_MODE=false
RUN npm run build:hosted

FROM python:3.13.17-slim-bookworm AS dependencies
COPY backend/requirements.txt /tmp/requirements.txt
RUN python -m venv /opt/runtime && /opt/runtime/bin/pip install --no-cache-dir --only-binary=:all: -r /tmp/requirements.txt \
    && /opt/runtime/bin/pip check

FROM python:3.13.17-slim-bookworm
ENV PATH=/opt/runtime/bin:$PATH PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 LINGUASEED_HOSTED=true
WORKDIR /srv/backend
COPY --from=dependencies /opt/runtime /opt/runtime
COPY backend/app/ ./app/
COPY backend/migrations/ ./migrations/
COPY backend/alembic.ini backend/linguaseed_pack.py ./
COPY --from=frontend /build/dist/ /srv/frontend/dist/
COPY language-packs/fictional-meadow.zip /srv/language-packs/
RUN python -I -S linguaseed_pack.py /srv/language-packs/fictional-meadow.zip --word noru >/dev/null
USER 10001:10001
EXPOSE 10000
CMD ["python", "-m", "app.serve"]
