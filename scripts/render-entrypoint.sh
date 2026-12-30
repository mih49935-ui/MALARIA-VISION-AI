#!/bin/sh
set -eu

mkdir -p /app/backend/uploads/analysis /app/backend/uploads/gradcam /app/ai_training/models /tmp/.keras

# Initialize PostgreSQL schema idempotently when DATABASE_URL or DB_SERVER is set
if [ -n "${DATABASE_URL:-}" ] || [ -n "${DB_SERVER:-}" ]; then
    python3 /app/scripts/init_render_postgres.py
    if [ "${AUTO_SEED_SAMPLE:-false}" = "true" ] \
        && [ -n "${SAMPLE_ADMIN_PASSWORD:-}" ] \
        && [ -n "${SAMPLE_USER_PASSWORD:-}" ] \
        && [ -n "${SAMPLE_DOCTOR_PASSWORD:-}" ]; then
        python3 /app/scripts/seed_sample_data.py --allow-render-db --env-passwords
    fi
fi

CHECKPOINT_TARGET="/app/ai_training/models/malaria_mobilenetv2.keras"

# Optional authorized runtime provisioning for MobileNetV2 checkpoint
# Never commit .keras into public Git; pass private URL or Render Secret File cleanly.
if [ ! -f "$CHECKPOINT_TARGET" ]; then
    if [ -f "/etc/secrets/malaria_mobilenetv2.keras" ]; then
        cp /etc/secrets/malaria_mobilenetv2.keras "$CHECKPOINT_TARGET"
        echo "Loaded MobileNetV2 checkpoint from mounted secret file."
    elif [ -n "${MODEL_CHECKPOINT_URL:-}" ]; then
        echo "Provisioning authorized MobileNetV2 checkpoint from MODEL_CHECKPOINT_URL..."
        python3 - <<'PY'
import hashlib, os, urllib.request
from pathlib import Path

url = os.environ["MODEL_CHECKPOINT_URL"].strip()
token = os.environ.get("MODEL_CHECKPOINT_TOKEN", "").strip()
expected_sha = os.environ.get("MODEL_CHECKPOINT_SHA256", "").strip().lower()
target = Path("/app/ai_training/models/malaria_mobilenetv2.keras")
tmp = target.with_suffix(".keras.tmp")

req = urllib.request.Request(url)
if token:
    req.add_header("Authorization", f"Bearer {token}")

try:
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    if len(data) < 1000:
        raise RuntimeError(f"Downloaded file too small ({len(data)} bytes)")
    if expected_sha:
        actual = hashlib.sha256(data).hexdigest().lower()
        if actual != expected_sha:
            raise RuntimeError("MODEL_CHECKPOINT_SHA256 mismatch")
    tmp.write_bytes(data)
    tmp.replace(target)
    print(f"Checkpoint ready ({len(data)} bytes).")
except Exception as exc:
    tmp.unlink(missing_ok=True)
    print(f"Warning: could not provision checkpoint ({type(exc).__name__}); AI predict will return 503.")
PY
    else
        echo "No MobileNetV2 checkpoint present; web/DB/evaluation features ready, /api/ai/predict returns 503."
    fi
fi

cd /app/backend
exec uvicorn main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}" \
    --proxy-headers \
    --forwarded-allow-ips="*"
