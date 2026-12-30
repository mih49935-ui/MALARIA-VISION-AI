# Multi-stage Docker image for MALARIA VISION AI (React + FastAPI + PostgreSQL + MobileNetV2 CPU)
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

# Install Vietnamese Unicode TrueType fonts (for ReportLab PDF export) and TLS CA certificates
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
        fonts-dejavu-core \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy backend source, evaluation outputs, database scripts, and built frontend dist
COPY backend/ /app/backend/
COPY ai_training/outputs/ /app/ai_training/outputs/
COPY ai_training/models/malaria_mobilenetv2.keras /app/ai_training/models/malaria_mobilenetv2.keras
COPY database/postgres_schema.sql /app/database/postgres_schema.sql
COPY scripts/render-entrypoint.sh scripts/init_render_postgres.py scripts/seed_sample_data.py /app/scripts/
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

RUN mkdir -p /app/backend/uploads/analysis /app/backend/uploads/gradcam /app/ai_training/models /tmp/.keras \
    && sed -i 's/\r$//' /app/scripts/render-entrypoint.sh \
    && chmod +x /app/scripts/render-entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/scripts/render-entrypoint.sh"]
