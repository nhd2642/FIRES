#!/usr/bin/env bash
set -e
WEB=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
ROOT=$(cd "$WEB/.." && pwd)
source "$ROOT/tools/env_harmonic.sh"
mkdir -p "$WEB/run"
cd "$WEB"
# 단일 worker만 사용한다. supervisor가 종료할 때 PID와 시작 시각을 함께 검사한다.
exec "$WEB/.venv/bin/python" -m uvicorn backend.app:app --host 127.0.0.1 --port 8000 --workers 1
