# FIRES

ROS 2 Humble과 Gazebo Sim으로 만든 재난 현장 생존자 탐색 시뮬레이션입니다.
바퀴 로봇 Husky 한 대와 사족 로봇 Unitree A1 두 대가 한 팀으로 건물을 돌며 사람을 찾고, 그 위치를 모읍니다.

![월드 배치](docs/img/mission_layout.png)

## 동작 흐름

1. 사용자가 action `/husky/run_mission` 으로 임무를 요청합니다.
2. Husky가 건물 세트 앞 주차점까지 주행하고, A1 두 대가 뒤를 따라갑니다.
3. 도착하면 A1은 각자 맡은 구역에 들어가 프런티어 탐색을 하면서 지도를 만듭니다.
4. 카메라(YOLOv4-tiny)로 사람을 찾으면 위치를 Husky에게 보고합니다.
5. 탐색이 끝나면 시작 위치로 돌아오고, 다음 세트로 이동합니다. 세트 4곳과 공동 건물 1곳을 돌면 임무가 끝납니다.

탐색 중 Husky와 통신이 끊기면 A1은 지나온 길을 되짚어 돌아옵니다. 끊긴 동안 발견한 사람은 모아 두었다가 연결되면 보냅니다.

## 주요 구성

| 구분 | 내용 |
| --- | --- |
| 시뮬레이터 | Gazebo Sim (Fortress), `ros_gz` |
| 로봇 | Clearpath Husky A200 1대, Unitree A1 2대 (CHAMP 보행) |
| SLAM / 항법 | slam_toolbox (로봇별), Nav2 (MPPI 컨트롤러) |
| 지형 인식 | 깊이 센서로 본 경사와 단차를 비용지도에 반영 |
| 사람 인식 | OpenCV DNN, YOLOv4-tiny |

직접 정의한 인터페이스(`mission_interfaces`)는 다음과 같습니다.

- action: `RunMission`
- service: `SetComm`, `GetSurvivors`
- msg: `MissionState`, `Zone`, `SurvivorReport`, `SurvivorList`

누가 제공하고 누가 쓰는지, 무엇이 오가는지는 다음과 같습니다.

| 종류 | 이름 (형식) | 제공 → 쓰는 쪽 | 오가는 데이터 |
| --- | --- | --- | --- |
| action | `/husky/run_mission` (`RunMission`) | `husky_mission` ← `run_mission.sh`(`ros2 action send_goal`), 웹 관제 | 목표: 세트 수 / 피드백(1 s): 단계·찾은 수 / 결과: 성공 여부·생존자 위치·소요 시간. 취소하면 그 자리에서 종료 |
| service | `/husky/set_comm` (`SetComm`) | `husky_mission` ← 통신 시험(`mission_watch.py`), 웹 관제 | 요청: 통신 켬/끔 / 응답: 성공 여부 |
| service | `/husky/get_survivors` (`GetSurvivors`) | `husky_mission` ← 웹 관제, `ros2 service call` | 요청: 세트 이름(빈 값 = 전체) / 응답: 생존자 위치·설정상 수 |
| topic | `/mission/state` (`MissionState`, latched, 1 Hz) | `husky_mission` → 탐색·추종·복귀·지형 노드 8개 | 단계, 세트, 로봇별 구역 사각형, 통신 상태 |
| topic | `/husky/survivor_report` (`SurvivorReport`) | `survivor_detector` → `husky_mission` | 로봇, 번호, 위치, 인식 점수, 발견→보고 지연 |
| topic | `/husky/survivors` (`SurvivorList`, latched) | `husky_mission` → 웹 관제, 기록 도구 | 3 m 안 보고를 한 사람으로 묶은 생존자 위치(월드) |
| action·service (Nav2 표준) | `ComputePathToPose`, `FollowPath`, `GetCostmap` | Nav2 ← `nav_executor` | 목표 → 경로, 경로 → 추종 결과, 비용지도 → 목표 칸 보정 |

필드별 값은 [인터페이스 레퍼런스](https://nhd2642.github.io/FIRES/ko/reference/interfaces.html), 토픽 전체 목록은 [토픽 레퍼런스](https://nhd2642.github.io/FIRES/ko/reference/topics.html)에 있습니다.

## 실행 방법

Ubuntu 22.04 (WSL2 포함)와 ROS 2 Humble 환경을 기준으로 합니다.
WSL에서는 홈 디렉터리 아래에 받아야 합니다. `/mnt/c` 아래에 받으면 `ws/src` 심볼릭 링크가 깨집니다.

```bash
sudo apt update && sudo apt install -y ros-humble-desktop ros-humble-ros-gz ros-humble-ign-ros2-control \
  ros-humble-gazebo-ros ros-humble-gazebo-ros2-control \
  ros-humble-nav2-bringup ros-humble-slam-toolbox ros-humble-robot-localization ros-humble-ros2-control \
  ros-humble-ros2-controllers ros-humble-xacro ros-humble-joint-state-publisher ros-humble-joint-state-broadcaster \
  python3-colcon-common-extensions python3-opencv python3-matplotlib python3-pytest git build-essential

git clone https://github.com/nhd2642/FIRES.git ~/ros2_hw
cd ~/ros2_hw/ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install
source install/setup.bash
bash src/comm_relay/tools/run_mission.sh
```

전체 임무는 시뮬레이션 시간으로 약 15분, 실제 시간으로는 약 50분이 걸립니다(RTF 약 0.3인 PC 기준).
로그와 요약은 `results/` 아래에 남습니다. 시작하고 몇 분 뒤에 A1 두 대가 모두 움직이는지 확인하는 것이 좋습니다.

### Docker로 빌드와 단위 시험 확인

ROS를 설치하지 않은 환경에서도 Docker만 있으면 빌드와 단위 시험을 확인할 수 있습니다.

```bash
git clone https://github.com/nhd2642/FIRES.git
cd FIRES
docker build -t fires .
docker run --rm fires
```

`ros:humble` 이미지에서 패키지를 모두 빌드하고 단위 시험을 돌립니다. 처음에는 패키지를 내려받느라 20분 안팎이 걸릴 수 있습니다.
Ubuntu 22.04(WSL2)에서 확인했고, 시뮬레이션 전체 임무를 컨테이너 안에서 돌리는 것은 확인하지 않았습니다.

### 웹 관제로 지켜보기

브라우저에서 임무를 시작하고 공동 지도, 로봇 위치, A1 카메라, 생존자 보고를 볼 수 있습니다(`web_control/`, FastAPI + React).
실행 중인 시뮬에 붙어서 동작하므로 시뮬을 먼저 띄운 뒤 다른 터미널에서 켭니다.

```bash
START=0 SETS=1 bash ws/src/comm_relay/tools/run_mission.sh 1
bash web_control/start.sh      # 브라우저에서 http://localhost:8000
```

관제는 이 컴퓨터(`127.0.0.1`)에서만 열리고, 로봇을 직접 조종하는 명령은 없습니다. 설치와 사용법은 문서 사이트의 「웹 관제로 임무 지켜보기」에 있습니다.

## 결과

최종 설정으로 같은 임무를 10회 반복했습니다. 임무를 끝내고, 사람 보고가 정확히 11건이며, 11명 모두 1 m 안이고, 로그에 오류(Traceback)가 없어야 성공으로 셌습니다.

| 지표 | 결과 |
| --- | --- |
| 임무 성공 | 10회 중 9회 (한쪽 95 % 신뢰 하한 61 %) |
| 1 m 안에 찾은 사람 | 110명 중 109명 |
| 사람 위치 오차 | 평균 0.33 m, 최대 1.24 m |
| 넘어짐, 복귀 실패 | 0회 |
| 시뮬레이션 시간 | 879~1,132초 (중앙값 920초) |

- 실패한 1회는 사람 한 명의 위치가 1.24 m 틀리게 보고된 경우입니다.
- 모두 맵 하나, 같은 시작 조건에서 얻은 결과이며 이 맵은 조정에도 사용했습니다.
- 이와 별도로 개발 중에는 기동에 실패해 임무를 시작하지 못한 실행이 있었습니다.

자세한 조건과 수치는 `docs/mission_design.md`, `docs/experiments/` 에 있습니다.

## 알려진 한계

- 시뮬레이션에서만 시험했습니다.
- 카메라 시야에 들어오지 않은 사람은 놓칠 수 있습니다.
- 사람까지의 거리 어림에 오차가 있어, 3 m 안의 보고는 한 사람으로 묶습니다. 따라서 3 m 안에 있는 두 사람은 한 명으로 셉니다.
- A1끼리 서로 길을 막고 잠시 멈추거나, 드물게 몸이 닿을 만큼 겹치는 경우가 있습니다(10회 중 2회).
- 좁은 복도에서는 경로를 닫고 안쪽 방을 포기할 수 있습니다.

## 저장소 구조

```text
code/ros2_hw_gz_src/   ROS 2 패키지
  comm_relay/            임무 관리, Husky 주행, A1 추종·복귀, 사람 인식
  mission_interfaces/    action, service, msg 정의
  a1_exploration/        SLAM·Nav2 설정, 프런티어 탐색, 지도 병합
  terrain_perception/    지형 비용지도 층
  disaster_sim/          월드, Husky 모델, 임무 설정
  a1_champ/, champ/      A1 모델과 CHAMP 보행 제어기
ws/                    colcon 작업 공간, 인식 모델
docs/                  설계 문서와 실험 기록
docs_site/             Sphinx 문서 (한국어, 영어)
web_control/           웹 관제 (FastAPI + React)
results/               예시 실행 기록
tools/                 분석 도구
Dockerfile             빌드와 단위 시험 재현
```

배포된 문서 사이트: https://nhd2642.github.io/FIRES/ (한국어·영어)

문서 사이트는 아래처럼 빌드해서 `docs_site/_build/html/index.html` 을 열면 됩니다.

```bash
pip install -r docs_site/requirements.txt
make -C docs_site html
```

## 사용한 오픈소스

- [CHAMP](https://github.com/chvmp/champ): 사족 보행 제어기 (BSD, `code/ros2_hw_gz_src/champ/LICENSE`)
- [YOLOv4-tiny](https://github.com/AlexeyAB/darknet): 사람 인식 모델과 가중치
- Nav2, slam_toolbox, robot_localization, ros_gz

## 과목 정보

경북대학교(Kyungpook National University) '로봇운영체제실습' 과목의 프로젝트입니다.
