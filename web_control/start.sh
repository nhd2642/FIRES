#!/usr/bin/env bash
# ROS 경로·도메인을 자동 확인하고 관제만 실행한다.
set -e
WEB=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
exec python3 "$WEB/scripts/auto_start_control.py" "$@"
