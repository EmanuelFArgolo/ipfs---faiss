#!/usr/bin/env bash
set -euo pipefail

# Defaults
IPFS_PATH="${IPFS_PATH:-/data/ipfs}"
IPFS_API_URL="${IPFS_API_URL:-http://127.0.0.1:5001}"
API_HOST="${API_HOST:-0.0.0.0}"
API_PORT="${API_PORT:-8000}"
LOG_LEVEL="${LOG_LEVEL:-info}"

mkdir -p "$IPFS_PATH"
export IPFS_PATH

echo "[entrypoint] Using IPFS_PATH=$IPFS_PATH"

# Initialize IPFS repo if needed
if [ ! -f "$IPFS_PATH/config" ]; then
  echo "[entrypoint] Initializing IPFS repository..."
  ipfs init --profile=server
fi

# Ensure IPFS listens on all interfaces for API and Gateway
ipfs config Addresses.API /ip4/0.0.0.0/tcp/5001 || true
ipfs config Addresses.Gateway /ip4/0.0.0.0/tcp/8080 || true

# Enable PubSub gossipsub router
ipfs config --json Pubsub.Enabled true || true
ipfs config Pubsub.Router gossipsub || true

# CORS for API (useful for local tools)
ipfs config --json API.HTTPHeaders.Access-Control-Allow-Origin '["*"]' || true
ipfs config --json API.HTTPHeaders.Access-Control-Allow-Methods '["GET", "POST", "PUT", "OPTIONS"]' || true
ipfs config --json API.HTTPHeaders.Access-Control-Allow-Headers '["*"]' || true

# Start IPFS daemon in background or reuse existing
IPFS_PID=""
if pgrep -x ipfs >/dev/null 2>&1; then
  echo "[entrypoint] IPFS already running"
  IPFS_PID="$(pgrep -x ipfs | head -n1)"
else
  echo "[entrypoint] Starting IPFS daemon..."
  ipfs daemon --migrate=true --enable-pubsub-experiment &
  IPFS_PID=$!
fi

# Wait for IPFS API to become ready
ATTEMPTS=60
SLEEP=2
for i in $(seq 1 $ATTEMPTS); do
  # Kubo HTTP API expects POST for commands
  if curl -sfX POST "$IPFS_API_URL/api/v0/version" >/dev/null; then
    echo "[entrypoint] IPFS API is up"
    break
  fi
  echo "[entrypoint] Waiting for IPFS API ($i/$ATTEMPTS)..."
  sleep $SLEEP
  # If we started the daemon, ensure it hasn't crashed
  if [ -n "${IPFS_PID}" ] && ! kill -0 "$IPFS_PID" 2>/dev/null; then
    echo "[entrypoint] IPFS daemon exited unexpectedly" >&2
    wait "$IPFS_PID" || true
    exit 1
  fi
  if [ "$i" -eq "$ATTEMPTS" ]; then
    echo "[entrypoint] IPFS API did not become ready in time, continuing..." >&2
  fi
done

# Graceful shutdown handling
_term() {
  echo "[entrypoint] Caught termination signal, shutting down..."
  if [ -n "${IPFS_PID}" ] && kill -0 "$IPFS_PID" 2>/dev/null; then
    kill "$IPFS_PID" || true
    wait "$IPFS_PID" || true
  fi
  exit 0
}
trap _term SIGTERM SIGINT

# Start FastAPI app (replace shell with uvicorn)
echo "[entrypoint] Starting FastAPI on ${API_HOST}:${API_PORT} (log_level=${LOG_LEVEL})"
exec python -m uvicorn app.main:app \
  --host "${API_HOST}" \
  --port "${API_PORT}" \
  --log-level "${LOG_LEVEL}"
