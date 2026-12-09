# 임무 인터페이스 (mission_interfaces)

생존자 탐색 서비스를 쓰는 데 필요한 **사용자용 인터페이스**는 패키지 `mission_interfaces` 에 직접 정의했습니다.
이 페이지만 보고 임무를 요청하고, 진행을 지켜보고, 결과를 받을 수 있게 정리했습니다.

| 종류 | 이름 | 형식 | 제공 | 하는 일 |
| --- | --- | --- | --- | --- |
| action | `/husky/run_mission` | `mission_interfaces/action/RunMission` | husky_mission | 임무 요청 → 진행 피드백 → 생존자 목록 결과. 취소 가능 |
| service | `/husky/set_comm` | `mission_interfaces/srv/SetComm` | husky_mission | Husky-A1 통신 켜기/끄기 (통신 끊김 시험) |
| service | `/husky/get_survivors` | `mission_interfaces/srv/GetSurvivors` | husky_mission | 지금까지 확인한 생존자 조회 (전체 또는 세트별) |
| topic | `/mission/state` | `mission_interfaces/msg/MissionState` | husky_mission | 임무 단계·세트·구역·통신 (1 Hz, latched) |
| topic | `/husky/survivor_report` | `mission_interfaces/msg/SurvivorReport` | survivor_detector (A1) | 생존자 한 명 발견 보고 |
| topic | `/husky/survivors` | `mission_interfaces/msg/SurvivorList` | husky_mission | 확인한 생존자 목록 (latched) |

경로 계획·추종처럼 직접 만들기 어려운 부분은 오픈소스를 씁니다. Nav2 의 action `ComputePathToPose`·`FollowPath` 와
service `GetCostmap` 을 `nav_executor` 가 부릅니다. 무엇을 넣고 받는지는 아래 [Nav2 절](#nav2-액션서비스-nav_executor-가-부름)에 있고, 탐색 흐름은 {doc}`../concepts/exploration` 에 있습니다.

## 어떻게 흘러가나

```text
사용자 ──RunMission 목표 {num_sets}──▶ husky_mission ──/mission/state (TRANSIT, EXPLORE, ...)──▶ A1 노드들
   ▲                                     │  ▲
   │◀──피드백 1 Hz {state, found, expected}│  └── /husky/survivor_report ◀── survivor_detector (A1 카메라)
   │◀──결과 {success, survivors, ...}──────┘
   ├──SetComm {enabled}──▶ husky_mission (통신 0/1: A1 은 복귀, Husky 는 정지)
   └──GetSurvivors {set_name}──▶ husky_mission (지금까지 찾은 사람)
```

1. 시뮬과 로봇 노드를 띄웁니다. 임무를 직접 요청하려면 `START=0 bash src/comm_relay/tools/run_mission.sh` ({doc}`../tutorials/gui_manual_start`; 터미널의 `ROS_DOMAIN_ID` 를 스크립트가 출력한 값과 같게). `husky_mission` 은 `IDLE` 에서 기다립니다.
2. `RunMission` 목표를 보내면 세트마다 `TRANSIT`(Husky 이동, A1 추종) → `EXPLORE`(A1 두 대가 자기 구역 탐색) → 둘 다 탐색 시작 위치로 돌아오면 다음 세트.
3. A1 이 사람을 찾으면 `SurvivorReport` 가 오고, `husky_mission` 이 3.0 m 안 보고를 한 명으로 합쳐 `SurvivorList` 로 냅니다.
4. 요청한 세트를 다 마치면 `DONE` 이 되고 액션 결과로 생존자 목록이 돌아옵니다.

## 결과를 읽을 때 주의

`found` 와 생존자 목록은 **보고를 묶은 수**라 실제 사람 수와 다를 수 있습니다. 위치가 3.0 m 넘게 어긋나면 한 사람이 두 번 세어지고, 3 m 안에 있는 두 사람은 한 명이 됩니다 (M1 뒤 전체 실행 2 회에서는 정확히 11 건, {doc}`../results/limitations`). `found >= expected` 만으로 "모두 찾음"이라고 판단하지 말고 위치를 확인하세요.

## action: RunMission

```text
# 목표
uint32 num_sets                 # 할 세트 수 (0 = 시작 세트부터 끝까지). 시작 세트는 시뮬을 띄울 때 정함 (start_set)
---
# 결과
bool success                    # 요청한 세트를 모두 마침 (취소·중단이면 false)
string message
mission_interfaces/SurvivorList survivors
uint32 found                    # 찾은 생존자 수
uint32 expected                 # 마친 세트들의 설정상 생존자 수
float32 duration                # 임무에 걸린 시뮬 초
---
# 피드백 (1 s 마다)
mission_interfaces/MissionState state
uint32 found
uint32 expected                 # 지금까지 시작한 세트들의 설정상 생존자 수
```

- `IDLE` 일 때 한 번만 받습니다. 진행 중이거나 끝난(`DONE`) 뒤의 요청은 거절(REJECT)합니다. 다시 하려면 시뮬을 다시 띄웁니다.
- 취소하면 그 자리에서 `DONE` 이 되고(로봇은 탐색을 멈춤) 결과 상태는 `CANCELED`, `success` = false 입니다.

```bash
ros2 action send_goal --feedback /husky/run_mission mission_interfaces/action/RunMission "{num_sets: 0}"
```

## service: SetComm

```text
bool enabled                    # true = 통신 켬 (기본), false = 끔
---
bool success
string message
```

끄면 `husky_mission` 이 A1 하트비트(`/<ns>/comm_status`)를 멈춥니다. A1 은 1 초 뒤 이번 세트 탐색 시작 위치로 되돌아가고,
Husky 는 멈춥니다. 켜면 하던 단계를 이어 가고, 끊긴 동안 찾은 사람은 이때 보고됩니다 ({doc}`../tutorials/comm_loss`).

```bash
ros2 service call /husky/set_comm mission_interfaces/srv/SetComm "{enabled: false}"
ros2 service call /husky/set_comm mission_interfaces/srv/SetComm "{enabled: true}"
```

## service: GetSurvivors

```text
string set_name                 # 빈 문자열 = 전체, 세트 이름(set1 ...) = 그 세트 구역 안만
---
bool success                    # 세트 이름을 모르면 false
string message
mission_interfaces/SurvivorList survivors
uint32 expected                 # 그 범위의 설정상 생존자 수
```

```bash
ros2 service call /husky/get_survivors mission_interfaces/srv/GetSurvivors "{set_name: set2}"
```

## msg: MissionState (`/mission/state`)

```text
string phase                    # IDLE / TRANSIT / EXPLORE / REGROUP / DONE (상수 PHASE_* 로도 정의)
int32 set_index                 # 지금 세트 번호 (mission.yaml 의 sets 순서, 0 부터)
string set_name                 # set1 / set2 / set3 / set4 / common
mission_interfaces/Zone[] zones # EXPLORE·REGROUP 때만 채움
bool comm                       # Husky-A1 통신
```

`Zone` = `string robot`, `float64 x_min, x_max, y_min, y_max` (월드 = `shared_map` 좌표, m). 로봇마다 탐색할 사각형입니다.
A1 쪽 노드(`a1_follower`, `nav_executor`, `return_relay`, `frontier_detector`, `frontier_comm_filter`, `goal_assigner`, `terrain_node`)는
이 메시지만 보고 무엇을 할지 정합니다. 단계 뜻은 {doc}`../concepts/mission_state_machine`.

## msg: SurvivorReport (`/husky/survivor_report`)

```text
std_msgs/Header header          # frame_id = map (그 로봇 TF 트리의 map, 원점 = 그 로봇 스폰, 방향 = 월드)
string robot                    # a1_1 / a1_2
uint32 id                       # 그 로봇 안에서의 생존자 번호
geometry_msgs/Point position    # 생존자 위치 (m)
float32 score                   # 인식 점수 0~1
float32 delay                   # 발견 -> 보고까지 시뮬 초 (통신 끊김 동안 쌓이면 커짐)
```

## msg: SurvivorList (`/husky/survivors`, 서비스·액션 결과)

```text
std_msgs/Header header          # frame_id = world
geometry_msgs/Point[] people    # 생존자 위치 (월드, m)
```

## Nav2 액션·서비스 (nav_executor 가 부름)

경로 계획·추종은 Nav2 서버에 맡기고, 언제 무엇을 요청하고 결과를 어떻게 처리할지는 `nav_executor` 가 정합니다.
형식은 ROS 2 Humble 의 `nav2_msgs` 그대로이고, 아래 표는 FIRES 가 **실제로 채우는 값과 읽는 값**입니다.

| 종류 | 이름 | 형식 | 서버 | 부르는 때 |
| --- | --- | --- | --- | --- |
| action | `/<ns>/compute_path_to_pose` | `nav2_msgs/action/ComputePathToPose` | Nav2 planner_server (`GridBased` = NavFn, A* 끔) | 목표를 받을 때마다 경로만 계획 |
| action | `/<ns>/follow_path` | `nav2_msgs/action/FollowPath` | Nav2 controller_server (`FollowPath` = MPPI) | 계획한 경로를 따라갈 때, 홈 복귀가 계속 실패해 지나온 길을 거꾸로 따라갈 때 |
| service | `/<ns>/global_costmap/get_costmap` | `nav2_msgs/srv/GetCostmap` | Nav2 전역 비용지도 | 계획 전에 목표가 장애물 팽창 영역 안인지 볼 때 (`goal_refine` True) |

### action: ComputePathToPose

```text
# 목표
geometry_msgs/PoseStamped goal  # FIRES: /<ns>/nav_goal_local 로 받은 목표 (map 프레임, 보정 뒤)
geometry_msgs/PoseStamped start # FIRES: 비워 둠
string planner_id               # FIRES: 'GridBased' (파라미터 planner_id)
bool use_start                  # FIRES: False = 지금 로봇 위치에서 시작
---
# 결과
nav_msgs/Path path              # FIRES: 읽음. 점이 2 개 미만이면 실패로 봄
builtin_interfaces/Duration planning_time   # FIRES: 안 읽음
---
# 피드백: 없음
```

아래 표의 "블랙리스트" 는 `/<ns>/exploration_blacklist`(그 로봇만) 입니다. goal_assigner 가 그 목표를 60 s 동안 그 로봇에게 주지 않고, 같은 목표 둘레 1 m 에서 3 번 실패하면 nav_executor 가 900 s 동안 그 근처 목표를 받지 않습니다.

결과를 받으면 `nav_executor` 가 경로를 직접 검사합니다.

| 결과 | nav_executor 의 처리 |
| --- | --- |
| 서버가 요청을 거절 | 블랙리스트(`planner 거절`) 후 다음 목표 |
| 상태가 SUCCEEDED 가 아니거나 점 2 개 미만 | 블랙리스트. 같은 자리에서 `nudge_after`(3) 번 연속 실패면 국소 비용지도에서 가장 트인 쪽으로 옮겨 보기(0.3 m 이상) |
| 경로가 예전에 갇혔던 자리(`closed_radius` 0.4 m) 를 지남 | 블랙리스트(폐경로) |
| 경로가 다른 로봇 구역 안으로 `path_zone_margin`(0.15 m) 넘게 들어감 | 블랙리스트 (구역이 같은 공동 건물에서는 검사 안 함) |
| 그 밖 | `/<ns>/nav_executor/path` 로 내고, 경로 앞쪽이 45° 넘게 틀어져 있으면 제자리 회전 뒤 FollowPath |

### action: FollowPath

```text
# 목표
nav_msgs/Path path              # FIRES: 위에서 받은 경로 (map), 또는 지나온 길 (odom)
string controller_id            # FIRES: 'FollowPath' (MPPI)
string goal_checker_id          # FIRES: 'general_goal_checker' (도착 거리 0.20 m, 방향 무관)
---
# 결과
std_msgs/Empty result           # 내용 없음. FIRES 는 결과 상태(SUCCEEDED/ABORTED/CANCELED)만 봄
---
# 피드백
float32 distance_to_goal        # FIRES: 안 읽음
float32 speed                   # FIRES: 안 읽음
```

추종 중에는 피드백 대신 다른 토픽으로 감시합니다.

| 감시 | 입력 | 처리 |
| --- | --- | --- |
| 목표 시간 | 시뮬 시계 | `goal_timeout`(90 s, 홈 복귀는 300 s) 넘으면 취소 + 블랙리스트 |
| 0 명령 | `/<ns>/cmd_vel_nav_test` (컨트롤러 출력) | Nav2 명령 0 이 `zero_cmd_time`(8 s) 이어지면 취소 + 블랙리스트 + 벗어나기/옮겨 보기 |
| 기울기 | `/<ns>/imu/data` | `tilt_guard`(25°) 가 1 s 이어지면 취소, 정지, 블랙리스트. 45° 넘으면 넘어짐(FALLEN) |
| 통신 | `/<ns>/comm_mode` | NORMAL 이 아니면 취소, PAUSED (복귀 주행은 return_relay) |

| 결과 상태 | nav_executor 의 처리 |
| --- | --- |
| SUCCEEDED (탐색 목표) | 사건 `도착 x y`, `/exploration_visited` 발행 (그 둘레 1 m 는 이번 세트에 프런티어로 안 셈) |
| SUCCEEDED (홈) | `/<ns>/set_done` = 세트 번호, 상태 DONE |
| ABORTED 등 실패 | 블랙리스트. 같은 자리(0.5 m 안)에서 두 번째 추종 실패면 그 자리를 폐경로로 닫고 지나온 길로 1 m 물러남, 아니면 벗어나기 |
| CANCELED | 위 감시나 통신 단절로 nav_executor 가 취소한 것. 추가 처리 없음 |

### service: GetCostmap

```text
nav2_msgs/CostmapMetaData specs # FIRES: 비워 둠 (전역 비용지도 전체)
---
nav2_msgs/Costmap map           # FIRES: 읽음. 원시 비용 0~255, 255 = 모름
```

목표 칸 비용이 `goal_max_cost`(127) 이하이거나 모름(255)이면 그대로 둡니다. 아니면 `goal_refine_radius`(0.5 m) 안에서 그런 칸 중 가장 가까운 칸으로 옮기고, 없으면 그 목표를 블랙리스트에 넣습니다. 비용지도를 못 받으면 보정 없이 계획합니다.

## Python 에서 쓰기

```python
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from mission_interfaces.action import RunMission

rclpy.init()
node = Node('mission_client')
client = ActionClient(node, RunMission, '/husky/run_mission')
client.wait_for_server()
goal = client.send_goal_async(RunMission.Goal(num_sets=0),
                              feedback_callback=lambda f: print(f.feedback.state.phase, f.feedback.found))
rclpy.spin_until_future_complete(node, goal)
result = goal.result().get_result_async()
rclpy.spin_until_future_complete(node, result)
print([(p.x, p.y) for p in result.result().result.survivors.people])
```

`run_mission.sh` 도 같은 액션으로 임무를 시작하고, 결과·피드백을 결과 폴더의 `action.log` 에 남깁니다.
통신 시험(`COMM_OFF_AT`)은 `mission_watch.py` 가 `SetComm` 서비스를 부릅니다.
