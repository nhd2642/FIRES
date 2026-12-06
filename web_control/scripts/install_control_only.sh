#!/usr/bin/env bash
# 이미 준비된 ROS 환경에 관제 의존성만 설치한다. ROS/Gazebo/Node를 설치하지 않는다.
set -e
WEB=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$WEB"
python3 -m venv --system-site-packages .venv
if [ -d "$WEB/wheelhouse" ]; then
  .venv/bin/python -m pip install --no-index --find-links "$WEB/wheelhouse" -r requirements.lock
else
  .venv/bin/python -m pip install -r requirements.lock
fi
.venv/bin/python -c 'import fastapi, uvicorn, websockets; print("관제 의존성 설치 완료")'
echo "ROS 작업 공간을 source한 뒤 scripts/start_control_only.sh를 실행하세요."
