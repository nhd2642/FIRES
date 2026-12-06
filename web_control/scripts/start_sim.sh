#!/usr/bin/env bash
set -e
WEB=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$WEB/.."
export GUI=1 START=0 HOLD_AFTER_DONE=1
exec bash code/ros2_hw_gz_src/comm_relay/tools/run_mission.sh
