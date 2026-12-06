# FIRES 로컬 웹 관제

기존 로봇 제어를 바꾸지 않는 FastAPI + rclpy 관제 계층과 React + TypeScript + Vite 화면입니다.
실제 ROS 토픽만 표시합니다. 데모 모드나 ground_truth 구독은 없습니다.

## 실행과 종료

WSL Ubuntu-22.04에서 실행합니다.

```bash
cd /home/USER/ros2_hw_web_20261130
python3 web_control/manage.py start
python3 web_control/manage.py status
# Windows 브라우저: http://localhost:8000
python3 web_control/manage.py stop
```

취소된 임무는 원본 시스템에서 DONE 상태로 끝나며 재시작을 거절합니다. 새 임무를 준비하려면 다음 명령을 사용합니다.

```bash
python3 web_control/manage.py restart-sim
```

이 명령은 이 관리자가 시작한 시뮬레이션만 재시작하고 웹 서버는 유지합니다.
manager는 PID, /proc 시작 시각, 작업 디렉터리, 명령행을 함께 확인합니다. 다른 프로젝트나 같은 이름의 외부 프로세스는 종료하지 않습니다.
로그는 web_control/logs, PID 기록은 web_control/run에 있습니다.
Windows용 start_control.ps1 / stop_control.ps1도 제공합니다.
각 계층을 터미널에서 따로 실행하려면 scripts/start_backend.sh, scripts/start_sim.sh를 사용하고 Ctrl+C로 종료합니다.

## 설치와 개발

프로젝트 내부 .venv는 --system-site-packages로 ROS의 rclpy, cv2, numpy를 사용합니다.
FastAPI 의존성과 Node는 이 저장소 안에만 설치하며 시스템 패키지를 바꾸지 않습니다.
새로 설치할 때는 기존 Humble·Harmonic·gz_ros2_control과 ROS 작업 공간 빌드가 먼저 필요합니다.

```bash
bash web_control/scripts/setup.sh
# 프론트엔드만 다시 빌드
bash web_control/scripts/build_web.sh
# 단위 시험
source tools/env_harmonic.sh
cd web_control
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q tests
```

ROS_DOMAIN_ID 기본값은 71, GZ_PARTITION은 ros2_hw_web_20261130입니다. tools/env_harmonic.sh에서 현재 실행에만 적용합니다.
Vite 개발 서버가 필요하면 .tools/node/bin을 PATH에 추가하고 frontend에서 npm run dev를 실행합니다.
개발 서버의 /api와 /ws는 127.0.0.1:8000으로 프록시합니다. 기본 배포 실행은 FastAPI가 빌드된 화면도 함께 제공합니다.

## API

- GET /api/health: 백엔드 및 ROS 수신·서버 준비 상태
- GET /api/state: 최신 스냅샷, 수신 경과 시간, stale 판정
- WS /ws: 0.5초마다 최신 스냅샷. 재접속 시에도 최신 전체 상태 전송
- GET /api/topics: 연결 토픽, 메시지 형식, QoS, 만료 기준
- POST /api/mission/start: {"num_sets":0}, RunMission 시작 및 목표 UUID 반환
- POST /api/mission/cancel: 진행 중 Action 취소. 수락 응답은 실제 정지 완료와 구별
- POST /api/comm: {"enabled":false} 또는 true, SetComm 호출
- GET /api/survivors?set_name=set1: 실제 GetSurvivors 조회
- GET /api/maps/shared_map.png 또는 a1_1.png / a1_2.png
- GET /api/cameras/a1_1.jpg 또는 a1_2.jpg

API 스키마는 http://localhost:8000/docs 입니다.
외부에서 시작한 진행 중 임무도 해당 /husky/run_mission Action의 cancel_goal 서비스로 취소할 수 있습니다.
Action 결과·피드백은 이 백엔드가 시작해 유지 중인 목표에 대해 제공합니다. 백엔드 재시작 전 목표의 결과 복원은 구현하지 않았습니다.
이전 목표의 결과를 지어내지 않으며 ROS 상태·생존자 토픽은 재접속으로 다시 수신합니다.

## 좌표와 이미지

공통 지도는 OccupancyGrid의 origin, resolution, origin 회전을 적용합니다. Canvas의 화면 y축을 뒤집어 ROS의 +y 방향을 유지합니다.
로봇 위치는 /husky/pose와 /a1_N/pose_shared만 사용합니다. ground_truth를 사용하지 않습니다.
world와 shared_map은 현재 로봇 소스의 출발 기준 좌표를 공유합니다. 다른 frame은 임의로 같은 좌표로 간주하지 않습니다.
A1 개별 지도의 로봇·생존자 위치와 경로는 실제 map_anchor(x,y,theta)로 변환합니다. anchor 수신 전에는 변환할 수 없는 마커를 생략합니다.
원시 SurvivorReport.position은 로봇 로컬 map 좌표입니다. 집계 SurvivorList.people은 world 좌표입니다.
지도 PNG는 배열의 행 순서를 보존합니다. 웹에서 원점·회전·y축 방향을 함께 적용합니다.
지도 메타데이터와 다른 버전의 PNG 요청은 409로 거절해 잘못된 원점·크기로 표시하지 않습니다.
ROS Image의 step(행 패딩)과 rgb8/bgr8/rgba8/bgra8/mono8을 처리해 JPEG로 변환합니다.

## 연결과 제어

/clock_slow가 2.5초, /mission/state가 8초 넘게 수신되지 않으면 ROS 연결 중단으로 판단합니다.
포즈·IMU 기본 만료는 5초, 하트비트는 2.5초, 카메라는 8초, 지도는 30초입니다. 모두 벽시계 기준입니다.
느린 시뮬레이션에서는 카메라 프레임 간격이 길어질 수 있어 실제 수신 경과 시간을 표시합니다.
ROS 연결 중단 시 제어는 503으로 차단하고 지도는 마지막 수신 상태임을 표시합니다. 카메라는 만료 후 표시하지 않습니다.
WebSocket 메시지가 3초 이상 없으면 웹은 연결 중단으로 표시하고 자동 재접속합니다.
시뮬레이션 시각이 되돌아가면 이전 지도·영상·로봇 데이터와 Action 상태를 초기화합니다.
웹이나 백엔드 연결 해제만으로 임무를 자동 취소하지 않습니다. 임무 취소는 하드웨어 비상 정지가 아닙니다.
배터리 잔량이나 자동기립 복구 상태는 원본 인터페이스가 없어 표시하지 않습니다.
localhost만 바인딩하고 브라우저 제어 요청과 WebSocket의 Origin을 검사합니다. 인터넷 공개 배포를 구성한 것은 아닙니다.

## 검증 범위

단위 시험은 시간 만료, 초기화, 좌표 변환, 영상 패딩·색상, API 형식·Origin·WebSocket, 지도 버전과 프로세스 소유권을 검사합니다.
실제 연결 시험 tests/web_smoke.py는 브라우저에서 임무를 시작한 직후 실행하는 짧은 검사입니다.
이 도구는 실제 SetComm과 RunMission 취소를 호출합니다. 전체 임무를 반복 실행하지 않습니다.
최신 실행 결과와 미검증 사항은 저장소 루트 DEVELOPMENT_LOG.md에 있습니다.

참고: https://fastapi.tiangolo.com/advanced/websockets/
