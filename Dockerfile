# Multi-stage Docker image for MALARIA VISION AI (React + FastAPI + ODBC 18 + MobileNetV2)
FROM node:22-bookworm-slim AS frontend-builder

WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    TF_ENABLE_ONEDNN_OPTS=0 \
    TF_CPP_MIN_LOG_LEVEL=2 \
    KERAS_HOME=/tmp/.keras \
    PDF_FONT_REGULAR=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf \
    PDF_FONT_BOLD=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf

WORKDIR /app

# Install system dependencies, DejaVu Vietnamese fonts, and Microsoft ODBC Driver 18 for SQL Server
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        gnupg2 \
        g++ \
        unixodbc \
        unixodbc-dev \
        fonts-dejavu-core \
    && mkdir -p /usr/share/keyrings \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc \
        | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
    && curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list \
        > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r /app/backend/requirements.txt \
    && apt-get purge -y --auto-remove g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy backend source, evaluation outputs, database reference scripts, and built frontend dist
COPY backend/ /app/backend/
COPY ai_training/outputs/ /app/ai_training/outputs/
COPY database/ /app/database/
COPY scripts/render-entrypoint.sh scripts/seed_sample_data.py /app/scripts/
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

RUN mkdir -p /app/backend/uploads/analysis /app/backend/uploads/gradcam /app/ai_training/models /tmp/.keras \
    && sed -i 's/\r$//' /app/scripts/render-entrypoint.sh \
    && chmod +x /app/scripts/render-entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/scripts/render-entrypoint.sh"]
