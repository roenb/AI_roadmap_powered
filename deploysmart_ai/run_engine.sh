#!/usr/bin/env bash
# Start the DeploySmart readiness engine (Linux / macOS).
#   ./run_engine.sh                 -> http://localhost:8090   (admin: /admin)
#   HOST=0.0.0.0 PORT=8090 ./run_engine.sh     to serve your LAN
# Uses the stack venv if STACK_VENV is set or ../stack/.venv exists; otherwise creates engine/.venv.
set -euo pipefail
cd "$(dirname "$0")"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8090}"
PY=""
for cand in "${STACK_VENV:-}" "$HOME/stack/.venv"; do
  if [ -n "$cand" ] && [ -x "$cand/bin/python" ]; then PY="$cand/bin/python"; break; fi
done
if [ -z "$PY" ]; then
  BASEPY="${BASEPY:-python3}"
  if [ ! -x engine/.venv/bin/python ]; then
    "$BASEPY" -m venv engine/.venv
    engine/.venv/bin/python -m pip install -q --upgrade pip
    engine/.venv/bin/python -m pip install -q -r engine/requirements.txt
    ( cd vendor/wheels && sha256sum -c --quiet SHA256SUMS.txt ) || { echo "private wheel checksum mismatch"; exit 1; }
    for w in ${PRIVATE_WHEELS:-vendor/wheels/*.whl}; do engine/.venv/bin/python -m pip install -q --no-deps "$w"; done
  fi
  PY=engine/.venv/bin/python
fi
[ -f engine/.env ] || { cp engine/.env.example engine/.env; echo "created engine/.env from the example - edit DS_LAN_BASE_URL and SMTP"; }
"$PY" -c "import sprintcouncil, atlasforge, sf_smartgate, sf_smartroute, sf_smartllmcost, reportlab" \
  || { echo "missing packages: install the stack (Create-ENV/setup.sh) or set STACK_VENV"; exit 1; }
exec "$PY" -m engine --host "$HOST" --port "$PORT"
