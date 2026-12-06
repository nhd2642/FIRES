#!/usr/bin/env bash
# 관제만 실행한다. 기존 Gazebo 및 로봇 노드를 기동하거나 종료하지 않는다.
set -e
WEB=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
if [ ! -x "$WEB/.venv/bin/python" ]; then
  echo "먼저 bash scripts/install_control_only.sh를 실행하세요." >&2
  exit 1
fi
if [ -z "${ROS_DISTRO:-}" ]; then
  if [ ! -f /opt/ros/humble/setup.bash ]; then
    echo "ROS 환경이 없습니다. 기존 ROS 설치의 setup.bash를 먼저 source하세요." >&2
    exit 1
  fi
  source /opt/ros/humble/setup.bash
fi
SETUP=${1:-${FIRES_ROS_SETUP:-}}
if [ -n "$SETUP" ]; then
  if [ ! -f "$SETUP" ]; then echo "ROS 작업 공간 setup 파일이 없습니다: $SETUP" >&2; exit 1; fi
  source "$SETUP"
fi
if [ -n "${2:-}" ]; then export ROS_DOMAIN_ID="$2"; fi
export FIRES_WEB_PORT=${FIRES_WEB_PORT:-8000}
"$WEB/.venv/bin/python" "$WEB/scripts/check_control_environment.py"
cd "$WEB"
echo "관제만 실행합니다. ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0}, 주소 http://localhost:$FIRES_WEB_PORT"
echo "종료: Ctrl+C. 기존 시뮬레이션은 계속 실행됩니다."
exec "$WEB/.venv/bin/python" -m uvicorn backend.app:app --host 127.0.0.1 --port "$FIRES_WEB_PORT" --workers 1
