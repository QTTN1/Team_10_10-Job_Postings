# Stage 1: build the React site into static files.
FROM node:20-alpine AS frontend-build
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
# "true" = demo mode (sample results). Build with --build-arg VITE_USE_MOCK=false for the real model.
ARG VITE_USE_MOCK=false
ENV VITE_USE_MOCK=$VITE_USE_MOCK
RUN npm run build

# Stage 2: the API only (used by docker compose for local development).
FROM python:3.11-slim AS api
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
COPY jobguard_phase1_5/requirements.txt jobguard_phase1_5/rag_requirements.txt ./jobguard_phase1_5/
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]

# Stage 3 (default, what a host builds): the API plus the built site on one address.
# The site lives in /srv/web, outside /app, so the dev volume mount (.:/app) never hides it.
FROM api AS web
COPY --from=frontend-build /build/dist /srv/web
CMD ["sh", "-c", "uvicorn api.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
