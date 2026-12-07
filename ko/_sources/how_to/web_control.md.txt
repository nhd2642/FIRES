# 웹 관제로 임무 지켜보기

임무가 도는 동안 지도, 로봇 위치, A1 카메라, 생존자 보고를 브라우저 한 화면에서 봅니다. 팀원이 따로 만든 FastAPI + React 프로그램(`web_control/`)이며, **실행 중인 시뮬레이션에 붙어서 보기만 하고** 로봇 제어 코드는 바꾸지 않습니다. 실제 ROS 토픽만 표시하고 데모 모드는 없습니다.

```{screenshot} web_control_explore.png
EXPLORE 단계의 관제 화면
```

## 실행

시뮬을 먼저 띄웁니다. 임무를 자동으로 시작하지 않게 `START=0` 으로 둡니다.

```bash
START=0 SETS=1 bash ws/src/comm_relay/tools/run_mission.sh 1
```

다른 터미널에서 관제를 켭니다.

```bash
bash web_control/start.sh
```

브라우저에서 `http://localhost:8000` 을 엽니다. 스크립트는 실행 중인 `husky_mission` 프로세스에서 ROS 작업 공간과 `ROS_DOMAIN_ID` 를 찾아 관제에만 적용합니다. 그래서 경로나 도메인을 직접 적을 필요가 없습니다. 화면의 **임무 시작** 으로 `RunMission` 을 보냅니다. 관제는 임무를 자동으로 시작하지 않습니다.

| 옵션 | 뜻 |
| --- | --- |
| `--port 8011` | 8000 번 포트가 쓰이고 있을 때 다른 포트로 |
| `--pid 1234` | 환경이 여러 개 잡힐 때 `husky_mission` 의 PID 를 지정 |
| `--no-browser` | 브라우저를 자동으로 열지 않음 |

Ctrl+C 는 관제만 끄고 시뮬레이션은 그대로 둡니다. 웹을 닫거나 관제를 꺼도 임무는 취소되지 않습니다. **임무 취소** 버튼도 하드웨어 비상 정지가 아닙니다.

## 화면에서 볼 수 있는 것

| 영역 | 내용 |
| --- | --- |
| 임무 진행 | 단계(`TRANSIT`·`EXPLORE`·`REGROUP`·`DONE`), 현재 세트, 생존자 집계, 시뮬 시각 |
| 로봇 상태 | Husky·A1 두 대의 위치, 통신 상태, 탐색 실행기 상태 |
| 공통 수색 지도 | `/shared_map` 위에 로봇, 탐색 구역 사각형, Frontier, 생존자 표시. A1 개별 지도로도 바꿔 볼 수 있음 |
| 현장 영상 | A1 두 대의 앞 카메라 |
| 생존자 보고 | 발견 위치, 보고한 A1, 인식 점수 |
| 통신 시험 | **통신 단절** / **통신 복구** (`SetComm`) |
| 실시간 이벤트 | 임무 단계 전환, 통신 전환, 보고 도착 등 |

토픽이 만료 시간 안에 오지 않으면 그 칸을 "수신 대기" 나 "수신 중단" 으로 표시합니다. 지어낸 값을 보여 주지 않습니다. 만료 기준은 `web_control/backend/ros_bridge.py` 의 구독 등록 `bind(...)` 마지막 인자(`ttl`, 기본 5 초, 카메라는 8 초)입니다. `topic_bindings.json` 은 시작할 때 구독 목록을 기록하는 결과물이라 설정 파일이 아닙니다.

```{screenshot} web_control_done.png
임무 종료 후 관제 화면
```

:::{note}
위 두 번째 화면은 임무가 끝나 시뮬이 정리된 직후에 찍었습니다. 그래서 상단에 "관제 연결 끊김" 이 떠 있고 카메라가 비어 있습니다. 마지막으로 받은 지도와 생존자 2 명은 그대로 남아 있습니다.
:::

## 설치

팀원이 준 소스에는 `frontend/dist`(빌드 결과)가 들어 있어 Node 없이 바로 켤 수 있습니다. Python 의존성은 프로젝트 안 `.venv` 에 설치합니다.

```bash
cd web_control
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.lock
```

`python3-venv` 가 없는 PC 에서는 `ensurepip` 오류가 납니다. apt 설치 없이 아래처럼 우회할 수 있습니다.

```bash
python3 -m venv --without-pip --system-site-packages .venv
python3 -m pip install --target .venv/lib/python3.10/site-packages -r requirements.lock
```

화면 소스(`frontend/src`)를 고치려면 Node 22 와 `npm ci && npm run build` 가 필요합니다. 빌드 결과는 팀원의 기존 빌드와 해시가 같았습니다 (`SOURCE_HANDOFF.md`).

## 단위 시험

ROS 와 `mission_interfaces` 를 source 한 뒤 실행합니다.

```bash
source /opt/ros/humble/setup.bash
source ws/install/setup.bash
cd web_control
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest tests/test_backend.py tests/test_auto_start.py -q
```

기대 결과 (2026-12-06 확인): `15 passed`.

## 확인한 범위

2026-12-06 에 세트 1 한 번(`start_set` 1, 화면 없는 시뮬)에 관제를 붙여 확인했습니다. 임무는 사람 2/2 로 성공했습니다.

| 항목 | 결과 |
| --- | --- |
| 연결 | `run_mission`·`set_comm`·`get_survivors` 서버를 찾고 `ros_connected` |
| 임무 시작 | 관제 API 로 보내 `TRANSIT` → `EXPLORE` → `DONE` 이 화면과 이벤트에 반영 |
| 지도·로봇 위치 | `/shared_map` 과 로봇 마커, 탐색 구역 사각형, Frontier 표시 |
| 생존자 | 보고 2 건이 목록과 지도 마커(S01, S02)로 표시 |
| 통신 단절·복구 | `comm` 이 바뀌고 A1 이 `RETURNING` → `NORMAL` 로 전환됨이 이벤트에 표시 |
| 결과 | "요청한 세트 모두 마침", 발견 2 / 예상 2 |

:::{warning}
**확인하지 않은 것**
- 화면의 버튼을 직접 누르는 시험. 시작과 통신 전환은 같은 관제 API 를 `curl` 로 불러 확인했습니다.
- 임무 취소. 시험한 임무가 이미 끝난 뒤였습니다.
- 사람이 보는 실제 브라우저에서의 연속 표시. 화면은 헤드리스 Chrome 으로 찍은 스냅샷입니다.
- 전체 임무(세트 4 개 + 공동 건물). 세트 1 한 번만 돌렸습니다.
:::

## 보안

관제는 시뮬을 돌리는 PC 한 대 안에서만 쓰도록 만들어져 있습니다.

| 항목 | 내용 |
| --- | --- |
| 접속 | 이 컴퓨터(`127.0.0.1`)에서만 열리고, 허용 호스트는 `localhost` 뿐입니다 |
| 요청 출처 | 상태를 바꾸는 요청(임무 시작·취소, 통신 전환)은 `Origin` 을 검사해 다른 출처면 403 으로 거절합니다 |
| 조종 없음 | 로봇을 직접 움직이는 명령은 없습니다. 임무 요청·취소·통신 시험·조회만 합니다 |
| 입력 검사 | 세트 수는 0~5 정수, 통신은 켜기/끄기 값만 받습니다 |

ROS 2 통신 자체에는 인증·암호화가 없고, 원격 접속도 만들지 않았습니다. 실제 로봇에 올릴 때 더할 것(SROS 2, HTTPS·로그인, 하드웨어 비상 정지)은 {doc}`../service/deployment` 에 있습니다.

## 알려진 점

- **카메라가 자주 비어 보입니다.** 느린 시뮬(RTF 약 0.3)에서 카메라 프레임 간격이 5 초 안팎, 길게는 약 35 초까지 벌어졌습니다. 관제는 8 초 넘게 프레임이 없으면 영상을 지우므로 그 사이에는 "수신 대기" 로 보입니다. `ros_bridge.py` 에서 카메라 구독의 `ttl` 을 늘리면 완화됩니다. 아직 바꾸지 않았습니다.
- 관제 소스는 팀원 PC 의 별도 작업 폴더에서 만든 것이고, 원 저장소에는 이 코드가 들어 있는 커밋이 없습니다. 인계 문서(`web_control/SOURCE_HANDOFF.md`)가 출처와 검증 이력을 적고 있습니다.
- 지원 환경은 Ubuntu 22.04 / WSL, Python 3.10, ROS 2 Humble 입니다. Docker 안이나 다른 사용자의 프로세스는 자동 탐색 범위가 아닙니다.
