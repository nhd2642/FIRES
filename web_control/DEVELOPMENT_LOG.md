# 개발 기록

## 2026-11-30 — 1단계: 환경 검사 및 독립 소스 설치

### 설치 위치와 기준
- ZIP: `C:\Users\USER\Desktop\ros2_hw-main.zip` (65,861,184 bytes).
- SHA256: `1d9e0eca93a5ccfaf4e599b8bd4c3551d99995a91d5a632d525a2082214bd9f3`.
- WSL: Ubuntu-22.04, WSL2, Ubuntu 22.04.5, 사용자(이름 생략).
- 새 저장소: `/home/USER/ros2_hw_web_20261130`.
- 원격: https://github.com/nhd2642/ros2_hw.git
- 기준 커밋: `4e685f6d908d68e85bed23efcaf2eb27e2e02b18` (2026-11-30 13:28:12 +0900).
- 브랜치: `feature/web-control`.
- `ws/src -> ../code/ros2_hw_gz_src` 정상. ZIP을 해제하는 대신 최신 원격을 clone했다.
- ZIP과 491개 파일 내용 일치. 코드·문서 등 24개 파일 내용 차이. ZIP의 ws/src는 링크 대상으로 별도 비교됨.
- 차이에는 mission_logic.py, test_mission_logic.py, SurvivorList.msg 및 M1 관련 문서가 포함된다.

### 검사와 근거
- `/opt/ros/humble`, `/opt/ros/iron` 공존. 이번 빌드에는 Humble만 명시적으로 source.
- Harmonic: gz-harmonic 1.0.0, libgz-sim8 8.15.0.
- ros-humble-ros-gzharmonic 계열 0.244.12, ros2_control 2.54.3.
- rosdep check 결과 ign_ros2_control 및 Gazebo Classic 관련 의존성 누락.
- 소스 world.launch.py는 get_package_prefix('ign_ros2_control')을 사용한다.
- a1.urdf.xacro는 ign_ros2_control/IgnitionSystem 및 Ignition 플러그인을 사용한다.
- 기존 `/home/USER/gz_ros2_control_ws/install`에 Harmonic용 플러그인이 있으나 기본 Humble 환경에서 해당 패키지는 검색되지 않았다. 기존 설치의 호환성·출처는 미검증이다.
- 최신 HANDOFF의 M1 기록 확인. 기존 결과는 팀의 기록이며 이 PC에서 재현한 결과가 아니다.
- mission_interfaces의 msg 4종, srv 2종, action 1종과 CMakeLists.txt/package.xml 확인.
- 요청 문서와 run_mission.sh 열람. 첫 일괄 출력이 잘려 interfaces/topics/deployment 및 최신 HANDOFF를 별도 재열람했다. mission_design/system_structure 전체의 누락 없는 검토는 다음 단계에서 보완해야 한다.

### 실제 실행 명령 및 결과
```bash
git clone https://github.com/nhd2642/ros2_hw.git /home/USER/ros2_hw_web_20261130
cd /home/USER/ros2_hw_web_20261130
git switch -c feature/web-control
cd ws
source /opt/ros/humble/setup.bash
rosdep check --from-paths src --ignore-src
colcon build --symlink-install --parallel-workers 2
# 실패: champ_gazebo가 gazebo_ros2_control을 찾지 못함.
colcon build --symlink-install --parallel-workers 2 --packages-up-to disaster_sim a1_exploration terrain_perception comm_relay
# 성공: 9 packages finished [8.86s].
```
- 첫 빌드 로그: 저장소 루트 build_initial.log.
- 임무 패키지 빌드 로그: 저장소 루트 build_mission.log.
- 수정한 기존 소스 파일: 없음. 시스템 패키지 설치·제거: 없음.
- 초기 WSL 호출은 sandbox 접근 거부. 승인된 확장 권한으로 읽기 검사 및 신규 저장소 설치 실행.
- clone 첫 시도는 Windows/WSL 간 변수 전달 문제로 빈 경로 오류. 절대 경로 지정 후 성공.
- ZIP 검사 스크립트는 Python 3.10 미지원 hashlib.file_digest 호출을 sha256으로 교체 후 성공.

### 실행 전 해결할 사항
- 빌드 성공은 Harmonic 런타임 호환성을 증명하지 않는다. ign_ros2_control 누락과 플러그인·메시지 이름을 먼저 해결해야 한다.
- 원본 run_mission.sh cleanup은 전체 프로세스 이름 기반 SIGINT/SIGKILL, /dev/shm/fastrtps_* 삭제, ROS daemon 종료를 수행한다. ROS_DOMAIN_ID로 종료 범위가 제한되지 않는다. 기존 프로젝트 보호를 위해 실행하지 않았다.
- 다음 단계는 신규 저장소 내부에서만 Harmonic 호환과 실행별 프로세스 종료 범위를 검토하는 것이다. 시스템 변경이나 관리자 권한 설치가 필요하면 먼저 확인받는다.
- 실행 시 GUI=1, START=0 및 모든 프로세스의 동일한 ROS_DOMAIN_ID 적용 필요. 아직 도메인을 확정하거나 시뮬레이션을 실행하지 않았다.

### 미검증
Gazebo 월드, 로봇 생성·기립, 센서·TF, SLAM, Nav2, 탐색·추종·인식·통신 복귀, 자동기립 복구 전부 미검증.
웹 백엔드·프론트엔드 개발 및 통합 시험은 아직 시작하지 않았다. 가짜 데이터나 ground_truth 대체 사용 없음.

## 2026-11-30 — 2단계: Harmonic 호환성 및 실행 격리 검증

### 원본 주소 변경 확인
- 사용자 안내에 따라 origin을 `https://github.com/nhd2642/FIRES.git`으로 변경하고 fetch했다.
- 새 main: `943a15eeb925a7f132c8171cc89f1ddee1c1550d` (`FIRES 최종본`). 부모 없는 루트 커밋으로, 기존 main과 이력이 연결되지 않는다.
- 기존 기준 4e685f6과 비교했을 때 mission_interfaces, comm_relay/comm_relay, a1_champ, a1_exploration의 소스 diff는 비어 있다.
- 문서와 이력 정리가 포함된 64개 파일 차이를 확인했다. 현재 feature/web-control 기준 커밋은 4e685f6으로 유지했다. 강제 reset이나 자동 병합은 하지 않았다.

### 원인과 수정
1. Fortress용 메시지·플러그인 이름을 Harmonic용 gz.msgs, gz-sim, gz::sim 이름으로 변경했다.
2. ros2_control은 gz_ros2_control/GazeboSimSystem과 GazeboSimROS2ControlPlugin을 사용하도록 수정했다.
3. 기존 `/home/USER/gz_ros2_control_ws/install`의 Harmonic 플러그인을 현재 실행 환경에만 source했다. 해당 설치 및 시스템 패키지는 변경하지 않았다.
4. 플러그인 로그에는 기존 커스텀 제한 `A1_SIM_EFFORT_CAP_33_5_ENABLED`가 출력됐다. 이번 검증은 그 바이너리를 재사용한 조합이며, 순정 플러그인 검증으로 해석하면 안 된다.
5. 전역 이름 검색 기반 종료를 실행별 무작위 MISSION_RUN_TOKEN 검사로 교체했다. 다른 실행 토큰, 호출자, 조상 프로세스는 제외한다.
6. 공유 메모리 삭제와 ROS daemon 종료를 제거했다. 별도 clean 호출은 안내 후 코드 2로 끝낸다.
7. 실제 종료 시험에서 Bash가 foreground 감시 파이프라인 때문에 SIGINT 처리를 지연하는 문제를 발견했다. 감시 파이프라인을 background로 실행하고 wait하도록 변경했다.
8. ROS_DOMAIN_ID=71, GZ_PARTITION=ros2_hw_web_20261130을 이번 실행의 기본값으로 사용했다. 다른 터미널도 tools/env_harmonic.sh를 source한다.

### 수정 파일
- code/ros2_hw_gz_src/a1_champ/launch/a1.launch.py
- code/ros2_hw_gz_src/a1_champ/package.xml
- code/ros2_hw_gz_src/a1_champ/urdf/a1.urdf.xacro
- code/ros2_hw_gz_src/disaster_sim/launch/world.launch.py
- code/ros2_hw_gz_src/disaster_sim/launch/sim.launch.py
- code/ros2_hw_gz_src/disaster_sim/models/husky/model.sdf
- code/ros2_hw_gz_src/disaster_sim/scripts/make_world.py
- code/ros2_hw_gz_src/disaster_sim/worlds/disaster.world
- code/ros2_hw_gz_src/disaster_sim/worlds/mission.world
- code/ros2_hw_gz_src/comm_relay/tools/run_mission.sh

### 추가 파일
- code/ros2_hw_gz_src/comm_relay/tools/scoped_signal.py
- tools/env_harmonic.sh
- tools/verify_idle.py
- tools/verify_services.py
- tools/verify_cleanup.py
- tools/test_scoped_signal.py
- tools/HARMONIC_RUN.md

기존 보행, 추종, 탐색, 사람 인식, 속도 중재 알고리즘은 변경하지 않았다.

### 실행 명령
```bash
cd /home/USER/ros2_hw_web_20261130
source tools/env_harmonic.sh
cd ws
colcon build --symlink-install --parallel-workers 2 --packages-up-to disaster_sim a1_exploration terrain_perception comm_relay
cd ..
GUI=1 START=0 OUT=/home/USER/ros2_hw_web_20261130/results/harmonic_idle_01 bash code/ros2_hw_gz_src/comm_relay/tools/run_mission.sh
# 종료 처리 수정 후 재기동. 스크립트가 환경 파일을 직접 source한다.
GUI=1 START=0 OUT=/home/USER/ros2_hw_web_20261130/results/harmonic_idle_02 bash code/ros2_hw_gz_src/comm_relay/tools/run_mission.sh
source tools/env_harmonic.sh
OUT=/home/USER/ros2_hw_web_20261130/results/harmonic_idle_02 python3 tools/verify_idle.py
OUT=/home/USER/ros2_hw_web_20261130/results/harmonic_idle_02 python3 tools/verify_services.py
python3 tools/test_scoped_signal.py
OUT=/home/USER/ros2_hw_web_20261130/results/harmonic_idle_02 python3 tools/verify_cleanup.py
```

### 빌드 검사
- Harmonic 수정 후 임무 패키지 빌드: 9 packages finished [3.27s].
- git diff --check 통과.
- 두 실행 스크립트 bash -n 통과.
- 새 Python 도구 AST 구문 검사 통과.
- 실행 토큰 격리 단위 시험 3개 통과. 실제 자식 프로세스에 신호를 보내 다른 토큰의 동일 이름 프로세스가 보존되는지 검사했다.

### GUI·기립 검사
- GUI=1 START=0으로 두 차례 기동했다. 두 A1 effort 컨트롤러 활성 대기는 각각 23초였다.
- Windows의 Gazebo Sim (Ubuntu-22.04) 창에서 월드, Husky, 기립한 A1 두 대를 직접 확인했다.
- 두 로봇의 joint_group_effort_controller와 joint_states_controller는 서비스 조회 결과 모두 active였다.
- 두 번째 실행의 35초 벽시계 관측에서 IMU 최대 roll/pitch 절댓값: a1_1 약 0.1504°, a1_2 약 0.0337°.
- 첫 실행의 정답 Odometry z는 약 0.216m였다. ground_truth는 기립 평가에만 사용했고 지도·관제 위치로 대체하지 않았다.
- 초기 기립을 확인한 것이며, 넘어짐 후 자동기립 복구는 시험하지 않았다.

### 센서·TF 검사
- 두 번째 35초 수집에서 지정한 24개 토픽 중 미수신 토픽은 없었다.
- 두 A1 LiDAR, IMU, 실제 카메라 Image, Odometry, 동적 TF 및 정적 TF를 수신했다.
- 두 A1 LiDAR는 360 beam이며 유한한 실제 거리값이 있었다. 첫 실행 기준 유효 거리값 94개와 91개였다.
- 카메라 영상은 Gazebo bridge에서 받은 rgb8 640x480, 921600 bytes였다. 두 번째 실행에서 각각 11프레임과 6프레임을 받았다.
- map→odom→base_footprint→base_link 및 camera_link, lidar_link, imu_link로 이어지는 TF edge를 확인했다.
- Husky의 scan, imu, pose는 수신했다. Husky /odom을 독립 구독해 검사하지는 않았다.
- 최초 ros2 topic info가 일부 센서 publisher를 0개로 표시했지만 직접 구독에서는 실제 메시지를 수신했다. 그래프 조회만으로 센서 실패를 판정하지 않았다.

### SLAM 검사
- 두 A1 개별 map은 0.05m 해상도, 두 번째 실행에서 각각 8회 수신했다.
- 알려진 셀 수는 a1_1=4462, a1_2=5056이었다.
- 공통 지도는 shared_map 프레임, 187x260, 0.05m 해상도, 알려진 셀 8597개로 11회 수신했다.
- pose_shared와 Husky pose도 실제 ROS 메시지로 수신했다.
- 문서의 world 표기와 달리 실제 /shared_map 및 pose_shared의 header.frame_id는 shared_map이었다. 후속 웹 좌표 처리는 이 실측 결과와 소스를 기준으로 해야 한다.
- 정지 상태의 지도 생성·갱신을 확인했다. 이동 중 SLAM 정확도와 공통 지도의 정합 정확도는 이번 단계에서 평가하지 않았다.

### Nav2 검사
- a1_1, a1_2 planner_server 및 controller_server 네 개 모두 GetState 서비스 조회 결과 active였다.
- 첫 검증 도구는 서비스 발견 전에 요청해 NO RESPONSE를 기록했다. wait_for_service를 적용한 재검사와 두 번째 실행에서 모두 정상 응답했다.
- 두 번째 실행의 Nav2 네 서버 활성 대기는 3초였다.
- 임무는 IDLE을 유지했다. 경로 계획 액션과 실제 경로 주행은 실행하지 않았다.

### cleanup 실제 종료 검사
- 첫 종료 시험: 다른 토큰의 planner_server는 살아 있었지만 foreground pipeline으로 인해 이번 실행 종료가 지연됐다. 실패 기록은 harmonic_idle_01/cleanup_verification.json에 보존했다.
- wait 수정 후 두 번째 종료 시험: run PID 10285에 SIGINT를 보낸 뒤 이번 실행 토큰을 가진 잔여 프로세스 0개.
- 동일한 planner_server 이름을 가진 외부 시험 프로세스는 계속 살아 있었다. 확인 후 해당 시험 프로세스만 별도로 종료했다.
- 종료 중 원본 mission_watch.py는 rclpy ExternalShutdownException traceback을 출력했다. 이는 SIGINT 종료 과정의 로그이며, 잔여 프로세스는 없었다.
- 검증 후 이번 시뮬레이션은 종료된 상태다. 기존 프로젝트와 시스템 패키지는 변경하지 않았다.

### 남은 경고와 미검증
- trunk_A1.png 텍스처 누락 경고가 있다. 기본 모델 렌더링과 센서 수신은 확인했으며 텍스처는 추가하지 않았다.
- 일부 EKF update-rate 경고와 SLAM 초기 TF timestamp message drop 로그가 있다. 이후 지도와 TF는 수신됐다. 장시간 안정성은 미검증이다.
- GUI 실시간 비율은 화면상 약 27%였다. 실시간 성능 개선은 요청 범위에 포함하지 않았다.
- 넘어짐 후 자동기립, 실제 탐색·추종·사람 인식 결과·통신 단절 복귀·임무 취소는 이번 단계에서 실행하지 않았다.
- 웹 백엔드와 프론트엔드는 아직 개발하지 않았다.


## 2026-11-30 — 3단계: 실제 임무 통합 시험과 취소 후 재주행 결함 수정

### 범위와 환경 보존

실제 Gazebo 임무를 세 차례 실행했다. 첫 세트의 이동·탐색·생존자 보고와 지정한 통신·취소 동작을 검사했다.
전체 5세트를 완주한 시험은 아니다. 기존 WSL 프로젝트, 시스템 패키지, 기존 gz_ros2_control 설치는 변경하지 않았다.
ROS_DOMAIN_ID=71, GZ_PARTITION=ros2_hw_web_20261130을 유지했다. GUI=1, START=0으로 기동한 뒤 Python ActionClient로 RunMission을 요청했다.
검사 도구는 속도 명령을 발행하지 않는다. 기존 cmd_vel_arbiter의 출력을 구독하고 RunMission 및 SetComm 인터페이스만 제어했다.
ground_truth는 이동·위치 오차·취소 후 변위를 평가하는 데만 사용했다. 로봇의 SLAM 위치로 위장하거나 지도에 대입하지 않았다.

### 실제 실행 명령

```bash
cd /home/USER/ros2_hw_web_20261130
# N은 01, 02, 03_fixed. 각 실행은 별도 결과 폴더를 사용한다.
GUI=1 START=0 HOLD_AFTER_DONE=1 DUR=1200 OUT=/home/USER/ros2_hw_web_20261130/results/mission_integration_01 bash code/ros2_hw_gz_src/comm_relay/tools/run_mission.sh
source tools/env_harmonic.sh
OUT=/home/USER/ros2_hw_web_20261130/results/mission_integration_01 python3 -u tools/verify_mission.py
# 두 번째와 수정 후 세 번째는 홈 도착까지 통신 단절을 유지하는 시나리오로 실행했다.
SCENARIO=home_then_cancel OUT=/home/USER/ros2_hw_web_20261130/results/mission_integration_02 python3 -u tools/verify_mission.py
SCENARIO=home_then_cancel POST_CANCEL_WALL_SECONDS=45 OUT=/home/USER/ros2_hw_web_20261130/results/mission_integration_03_fixed python3 -u tools/verify_mission.py
python3 tools/analyze_mission.py results/mission_integration_01
python3 tools/analyze_mission.py results/mission_integration_02
python3 tools/analyze_mission.py results/mission_integration_03_fixed
```

HOLD_AFTER_DONE=1은 감시 도구가 끝나도 시뮬레이션을 유지한다. cleanup에 의한 강제 정지를 임무 취소의 정지 효과로 오인하지 않기 위한 실행 옵션이다.

### 첫 시험: 첫 세트 완료 후 다음 이동 단계에서 취소

- RunMission 목표가 수락됐고 TRANSIT→EXPLORE→다음 세트 TRANSIT으로 진행했다.
- Husky는 첫 주차점 약 x=9.46m까지 이동했다. 두 A1의 실제 이동과 follow 입력, 이후 nav 입력을 확인했다.
- 두 로봇에서 ComputePathToPose 성공, FollowPath 실행과 성공, 탐색 시작 위치 복귀를 확인했다.
- 두 카메라의 프레임 내용이 이동 중 바뀌었다. 실제 ROS Image의 첫 프레임을 PNG로 보존했다.
- GetSurvivors(set1)는 2명, expected=2로 응답했다.
- 생존자 위치 정답 일치 오차: 0.0689m / 0.1305m.
- 통신 단절은 35.000 시뮬 초 동안 유지했다. 두 A1이 RETURNING으로 실제 이동하고 Nav2는 PAUSED가 됐다.
- 복구 후 NORMAL과 Nav2 재개를 확인했다. 단절 중 발견된 a1_2 보고가 30.46 시뮬 초 지연되어 전달됐다.
- 첫 시험에서는 귀환 중 통신을 복구했으므로 단절 상태의 완전한 홈 도착(HOLD)은 확인하지 못했다. 두 번째 시험으로 보완했다.
- RunMission 취소 응답 return_code=0, goals_canceling에 해당 UUID, 결과 status=5(CANCELED), success=false, 메시지 '취소로 중단'을 수신했다.
- 취소 후 시뮬레이션을 계속 실행한 관측 구간에서 세 로봇의 명령은 모두 0이었다.

### 두 번째 시험: 단절 중 홈 도착 확인 및 결함 재현

- 두 A1이 통신 단절 상태에서 홈에 도착해 HOLD가 되는 것을 확인했다. 그 뒤 통신을 복구했다.
- 복구 후 홈 복귀 Nav2 FollowPath가 진행 중일 때 RunMission을 취소했다.
- Action은 CANCELED이고 임무 상태도 DONE이었지만, 약 5 시뮬 초 뒤 a1_1이 다시 PLANNING/FOLLOWING으로 전환됐다.
- 취소 뒤 최대 속도 명령 성분은 약 0.13082였으며(선속도/각속도 성분 중 최댓값), 관측 구간의 실제 변위는 약 0.0609m였다.
- 따라서 두 번째 시험의 targeted_checks_passed는 false다. 실패 원본 로그와 판정을 수정하지 않고 보존했다.

### 근본 원인과 최소 수정

nav_executor.Executor.on_mission()은 취소 때 active=false로 만들고 현재 목표를 취소한다.
그러나 tick()의 HOMING 재시도 분기는 active를 검사하지 않았다. 남은 home_phase='HOMING' 때문에 home_next가 되면 go_home()이 다시 실행됐다.
신규 저장소의 다음 분기에 self.active 조건 하나를 추가했다.

- 수정: code/ros2_hw_gz_src/comm_relay/comm_relay/nav_executor.py (홈 복귀 재시도 분기)
- 회귀 시험: code/ros2_hw_gz_src/comm_relay/test/test_cancel_homing.py
- 비활성 임무의 재시도 금지와 활성 임무의 정상 재시도 유지를 함께 검사한다.
- 수정 전: 1 failed, 1 passed. 비활성 임무에서도 go_home()이 호출되는 것을 재현했다.
- 수정 후 comm_relay 기존 시험 포함: 79 passed in 1.13s.
- comm_relay 재빌드: 1 package finished [3.47s].
- 보행·추종·탐색 전략은 재작성하지 않았다. 기존 설치나 다른 프로젝트에는 변경을 적용하지 않았다.

### 수정 후 세 번째 실제 재검증
- 단절 유지 시간: 35.098 시뮬 초. 두 A1 모두 단절 상태에서 HOLD가 됐다.
- 통신 복구 후 NORMAL과 홈 복귀 Nav2 추종을 확인한 뒤 Action을 취소했다.
- 취소 후 45초 벽시계 관측을 수행했다. 두 A1의 PLANNING/FOLLOWING 재활성화가 없었다.
- 취소 2 시뮬 초 이후 최대 명령 성분: {'husky': 0.0, 'a1_1': 0.0, 'a1_2': 0.0}.
- 같은 구간의 실제 변위(m): {'husky': 0.0, 'a1_1': 1.1012271060179954e-06, 'a1_2': 1.484498091104318e-06}.
- 수정 후 지정한 통합 검사 결과: True.

### 시험별 지도·위치·동작 수치

아래 위치 오차는 최신 공유 SLAM 자세와 최근 ground_truth를 비교한 평가값이다. 완전히 동기화한 정밀 측정은 아니다.

#### mission_integration_01

- 시나리오: first_set, 지정 검사 통과: True.
- 공유 SLAM 자세 최대 평가 오차(m): {'a1_1': 0.3580058281821836, 'a1_2': 0.1725053656167142, 'husky': 0.029999935860379218}.
- 관측된 최대 기울기(도): {'a1_1': 9.465236036513527, 'a1_2': 7.9350311075619855}. 넘어짐 판정(45°)은 발생하지 않았다.
- /shared_map: 알려진 셀 8806→62147, 지도 내용 변경=True, 수신 129회.
- /a1_1/map: 알려진 셀 4849→45955, 지도 내용 변경=True, 수신 92회.
- /a1_2/map: 알려진 셀 4891→49550, 지도 내용 변경=True, 수신 92회.
- TRANSIT:a1_1 실제 이동 궤적 길이 약 10.768m.
- TRANSIT:a1_2 실제 이동 궤적 길이 약 10.284m.
- TRANSIT:husky 실제 이동 궤적 길이 약 9.436m.
- EXPLORE:a1_1 실제 이동 궤적 길이 약 12.377m.
- EXPLORE:a1_2 실제 이동 궤적 길이 약 12.710m.
- EXPLORE:husky 실제 이동 궤적 길이 약 0.003m.
- 생존자 정답 일치 오차(m): [0.06885010467090732, 0.13050380318364946].
- Action 최종 status=5, found=2, expected=2.

#### mission_integration_02

- 시나리오: home_then_cancel, 지정 검사 통과: False.
- 공유 SLAM 자세 최대 평가 오차(m): {'a1_1': 0.17775287428363798, 'a1_2': 0.17297346363509278, 'husky': 0.029999424220005455}.
- 관측된 최대 기울기(도): {'a1_2': 6.890485987665024, 'a1_1': 11.266084171885975}. 넘어짐 판정(45°)은 발생하지 않았다.
- /a1_2/map: 알려진 셀 4754→46532, 지도 내용 변경=True, 수신 55회.
- /a1_1/map: 알려진 셀 4462→47488, 지도 내용 변경=True, 수신 55회.
- /shared_map: 알려진 셀 8332→60089, 지도 내용 변경=True, 수신 102회.
- TRANSIT:a1_2 실제 이동 궤적 길이 약 10.090m.
- TRANSIT:a1_1 실제 이동 궤적 길이 약 10.490m.
- TRANSIT:husky 실제 이동 궤적 길이 약 9.430m.
- EXPLORE:a1_2 실제 이동 궤적 길이 약 5.978m.
- EXPLORE:a1_1 실제 이동 궤적 길이 약 7.307m.
- EXPLORE:husky 실제 이동 궤적 길이 약 0.000m.
- 생존자 정답 일치 오차(m): [0.15415462735507499, 12.046277317089872].
- Action 최종 status=5, found=1, expected=0.

#### mission_integration_03_fixed

- 시나리오: home_then_cancel, 지정 검사 통과: True.
- 공유 SLAM 자세 최대 평가 오차(m): {'husky': 0.029999822240169477, 'a1_1': 0.2580568910839786, 'a1_2': 0.7264457179940609}.
- 관측된 최대 기울기(도): {'a1_1': 10.252381087490786, 'a1_2': 7.077149513508142}. 넘어짐 판정(45°)은 발생하지 않았다.
- /a1_1/map: 알려진 셀 4445→48123, 지도 내용 변경=True, 수신 95회.
- /a1_2/map: 알려진 셀 4930→50452, 지도 내용 변경=True, 수신 95회.
- /shared_map: 알려진 셀 8441→65226, 지도 내용 변경=True, 수신 143회.
- TRANSIT:a1_1 실제 이동 궤적 길이 약 10.447m.
- TRANSIT:husky 실제 이동 궤적 길이 약 9.425m.
- TRANSIT:a1_2 실제 이동 궤적 길이 약 9.884m.
- EXPLORE:a1_1 실제 이동 궤적 길이 약 10.453m.
- EXPLORE:husky 실제 이동 궤적 길이 약 0.000m.
- EXPLORE:a1_2 실제 이동 궤적 길이 약 14.365m.
- 생존자 정답 일치 오차(m): [0.06387304210846342, 0.6447786656051581].
- Action 최종 status=5, found=2, expected=0.

### 원본 판정과 인터페이스 해석

원본 mission_watch.py는 전체 11명 발견과 임무 완료를 기준으로 하므로, 의도적으로 중도 취소한 실행에서 RESULT FAIL을 출력한다.
이를 전체 임무 PASS로 바꾸지 않았다. integration_verdict.json의 통과는 각 시나리오에 명시한 검사에만 해당한다.
두 번째·세 번째 실행은 취소 시점에 첫 세트가 아직 완료되지 않았다. RunMission 결과 expected=0은 서버가 '완료한 세트'만 세는 현재 구현 때문이다.
GetSurvivors(set1)의 expected=2와 의미가 다르므로 후속 관제 화면에서 혼동하면 안 된다.

### 추가 기록과 제한

- 첫 이동 중 controller_manager 조회 1건이 TIMEOUT이었다. 이후 동일 서비스 재조회에서 두 로봇 모두 active 응답을 받았다. Nav2 네 서버도 active였다.
- 홈 복귀 보완 관찰기를 첫 복구 뒤에 시작해 제어 요청 없이 종료한 시행착오가 있었다. 해당 관찰기를 제거하고 별도 시뮬레이션을 재기동해 두 번째 시험을 수행했다.
- 새 도구: tools/verify_mission.py, tools/analyze_mission.py. 기존 실행 스크립트에는 HOLD_AFTER_DONE 옵션만 추가했다.
- 각 실행은 cleanup 검사로 이번 실행의 잔여 프로세스 0개와 외부 동일 이름 프로세스 보존을 확인한 뒤 종료했다.
- 전체 5세트 완주, 장시간 안정성, 다양한 장애물 배치, 넘어짐 후 자동기립, 실제 하드웨어 비상 정지는 미검증이다.
- 웹 백엔드·프론트엔드 및 웹 연결 해제·재연결 시험은 아직 수행하지 않았다.

### 증거 파일

각 results/mission_integration_* 폴더의 probe_events.jsonl, probe_samples.jsonl, integration_summary.json, integration_verdict.json 및 기존 mission.log, motion.csv, timeline.csv, summary.txt를 보존했다.
단위 시험 수정 전·후 출력은 mission_integration_02/regression_before.log와 regression_after.log에 있다.


## 2026-11-30 — 4단계: 실제 ROS 관제 백엔드 및 웹 화면

### 요청 반영과 범위

FastAPI + rclpy 백엔드와 React + TypeScript + Vite 웹을 web_control/에 독립적으로 추가했다.
사용자의 '불필요한 시뮬레이션을 건너뛰고 실제 연결 웹을 우선' 요청을 반영해 전체 임무를 반복하지 않았다.
실제 브라우저에서 임무를 시작한 뒤 이동·통신·취소 전달만 짧게 검사했다. 마지막에는 새 시뮬레이션을 IDLE로 준비해 웹을 계속 볼 수 있게 했다.
이번 단계에서 기존 로봇 소스, 이전 프로젝트, 시스템 ROS/Gazebo/패키지를 추가 수정하지 않았다. feature/web-control 브랜치를 유지했다.

### 구현 구조

- backend/state.py: 스레드 안전 최신 상태, 이벤트 200건·보고 100건 한도, 수신 경과 시간과 만료 상태.
- backend/ros_bridge.py: rclpy executor 전용 스레드, guard condition과 최대 32개 명령 큐, ActionClient 및 Service Client.
- backend/app.py: FastAPI HTTP, WebSocket, 지도 PNG, 카메라 JPEG, 빌드된 웹 제공.
- frontend/src/App.tsx: 임무 시작·취소, 통신 시험, 로봇 상태, 영상, 보고, 결과, 이벤트.
- frontend/src/MapView.tsx: 실제 OccupancyGrid와 포즈·생존자·탐색 정보 Canvas 표시, 개별 지도 선택, 확대·이동·맞춤.
- manage.py: 이 프로젝트 소유 프로세스 시작·종료·상태 확인. PID와 시작 시각, cwd, 명령행을 함께 검사.
- scripts/: 현재 실행에만 환경을 적용하는 설치·빌드·개별 실행 스크립트.
- Windows start_control.ps1 / stop_control.ps1 제공.

관제에는 cmd_vel 발행자를 만들지 않았다. 속도 중재기를 우회하지 않는다. ground_truth 토픽은 구독하지 않는다.
배터리나 자동기립 복구 상태를 생성하지 않는다. 데이터가 없으면 '—', 수신 대기, 상태 미확인으로 표시한다.

### 실제 연결과 데이터 계약

- 직접 연결한 토픽 32개. 실제 목록·타입·구독 QoS는 web_control/topic_bindings.json 및 GET /api/topics에 기록했다.
- RunMission은 목표 수락 UUID, 피드백, 취소 수락, 실제 ROS 결과 status와 result를 구별해 전달한다.
- SetComm은 실제 /husky/set_comm을 호출한다. GetSurvivors도 실제 서비스를 호출한다.
- 서버가 받는 제어 요청은 ROS 실행 스레드에서만 수행한다. 응답 시간이 지나 취소된 대기 요청은 나중에 실행하지 않는다.
- 웹과 백엔드 연결이 끊겼다는 이유만으로 로봇 임무를 임의로 취소하지 않는다.
- 백엔드가 시작한 Action의 피드백·결과는 웹 재접속에도 유지된다. 백엔드 자체 재시작 전 목표 결과를 복원하는 기능은 없다.
- 다른 클라이언트가 시작한 진행 중 임무는 해당 RunMission cancel_goal 서비스로 취소할 수 있다. 이 외부 목표 취소 분기는 이번 짧은 실동 시험에서는 별도 검증하지 않았다.
- /clock_slow 2.5초 또는 /mission/state 8초 만료 시 ROS 연결 중단으로 판단하고 제어를 503으로 차단한다.
- 카메라 만료는 8초, 지도는 30초, 포즈·IMU는 기본 5초다. 실제 수신 경과 시간은 WebSocket에 포함한다.
- 카메라 수신 간격이 길어지는 경우가 관찰됐다. 만료 시 오래된 프레임을 정상 영상으로 유지하지 않고 수신 대기로 전환한다. 간격 변동의 원인을 렌더링과 ROS 전송으로 분리해 측정하지는 않았다.
- 일부 CLI topic info는 publisher=0으로 표시했지만 실제 구독 데이터와 디코딩된 이미지 수신을 확인했다. 이를 센서가 없다는 근거로 사용하지 않았다.
- WebSocket은 0.5초마다 현재 스냅샷을 전송한다. 대용량 지도·영상은 변경 버전만 알리고 별도 PNG/JPEG로 받는다.
- 느린 WebSocket 전송은 3초 제한을 두고 종료한다. 브라우저는 재연결하고 최신 전체 스냅샷을 다시 받는다.
- 지도는 원점·해상도·원점 회전을 적용하고 화면 y축을 뒤집어 +y 방향을 유지한다. 다른 버전의 지도 PNG는 409로 거절한다.
- world/shared_map 좌표 관계는 현재 프로젝트 소스의 출발 기준 좌표 정의를 사용한다. 임의 프레임을 자동으로 동일시하지 않는다.
- 개별 지도에서는 map_anchor의 평행 이동·회전으로 공통 좌표의 마커를 변환한다. 원시 생존자 보고의 로컬 좌표와 집계 목록의 world 좌표를 구분한다.
- Image.step의 행 패딩과 RGB/BGR/그레이 형식을 처리한다. 실제 640×480 카메라 JPEG를 브라우저에서 확인했다.

### API

GET /api/health, /api/state, /api/topics, /api/survivors, /api/maps/{name}.png, /api/cameras/{robot}.jpg
POST /api/mission/start, /api/mission/cancel, /api/comm
WS /ws
스키마: http://localhost:8000/docs
localhost 바인딩 및 브라우저 Origin 검사만 구성했다. 외부 공개 서비스나 계정 인증을 구축한 것은 아니다.

### 설치 버전과 환경 보존

- Python 의존성 실제 버전: {'fastapi': '0.162.5', 'uvicorn': '0.54.0', 'websockets': '16.1.1', 'httpx': '0.29.0', 'pytest': '6.2.5'}.
- Node 22.23.5는 공식 nodejs.org 배포본 SHA256을 검증하고 web_control/.tools에만 설치했다.
- FastAPI 등은 web_control/.venv에만 설치했다. --system-site-packages로 기존 rclpy·cv2·numpy를 사용한다.
- Python requirements.lock 및 npm package-lock.json을 저장했다. frontend 빌드 결과도 정적 제공한다.
- npm 설치 시 감사 결과는 0 vulnerabilities였다. 별도의 침투 시험이나 보안 인증을 수행한 것은 아니다.

### 실제 실행 명령

```bash
cd /home/USER/ros2_hw_web_20261130
# 개별 계층 최초 실행과 짧은 시험
bash web_control/scripts/start_backend.sh
GUI=1 START=0 HOLD_AFTER_DONE=1 DUR=300 OUT=/home/USER/ros2_hw_web_20261130/results/web_backend_smoke_01 bash code/ros2_hw_gz_src/comm_relay/tools/run_mission.sh
# 브라우저 http://localhost:8000 에서 임무 시작 버튼 클릭 후
web_control/.venv/bin/python web_control/tests/web_smoke.py
# 최종 관리 실행
python3 web_control/manage.py start
python3 web_control/manage.py status
# 종료
python3 web_control/manage.py stop
# 취소한 임무를 다시 준비할 때
python3 web_control/manage.py restart-sim
```

위 restart-sim 명령은 제공했으나 불필요한 추가 시뮬레이션 기동을 피하기 위해 이번에는 별도 실행하지 않았다.
기능별 종료·재시작과 최종 통합 start/status는 실제 수행했다. 백엔드만 재시작한 뒤 실행 중 ROS에 재연결되는 것도 확인했다.

### 단위·빌드 검사

- TypeScript 검사와 Vite production build 통과. React 19 계열, Vite 7.3.8.
- 백엔드 단위 시험 7 passed in 0.99s.
- 검사 내용: stale/초기화, 좌표 회전·이동, Image 행 패딩·RGB 색상, API 형식과 Origin, WebSocket, 지도 버전·카메라 만료, 관리 프로세스 소유권, 취소된 명령 큐 처리.
- git diff --check 통과.

### 실제 ROS·HTTP·WebSocket 검사

- browser_start_action_accepted: True.
- ground_truth_not_subscribed: True.
- live_motion_received: True.
- duplicate_start_rejected: True.
- all_real_map_pngs: True.
- both_real_camera_jpegs: True.
- comm_loss_reaches_ros: True.
- comm_recovery_reaches_ros: True.
- cancel_actual_action_result: True.
- survivor_service_actual_response: True.
- ws_multiple_live_frames: True.
- ws_reconnect_snapshot: True.
- WebSocket에서 관측한 Husky x: 5.280m → 5.692m.
- 실제 취소 결과: status=5, message=취소로 중단, duration=35.480 시뮬 초.
- Windows PowerShell에서도 http://localhost:8000/api/health에 접속해 ROS 연결 true와 Action·Service 준비 상태 true를 확인했다.
- 웹 버튼을 클릭해 '임무 시작 수락'을 확인했다. API 취소 뒤 실제 ROS 결과 CANCELED가 전송됐다.
- 시뮬레이션 종료 뒤 ros_connected=false 및 임무 시작 503을 확인했다. 웹 제어가 비활성화되고 영상·로봇·지도에 중단 상태가 표시되는 것을 확인했다.
- 새 백엔드와 시뮬레이션으로 재연결한 최종 상태는 IDLE이다. 실제 지도 3개, 카메라 2개, WebSocket을 다시 수신했다.
- 최종 재연결 real_ros_reconnected: True.
- 최종 재연결 idle_ready: True.
- 최종 재연결 old_action_cleared: True.
- 최종 재연결 three_maps_after_backend_restart: True.
- 최종 재연결 two_cameras_after_backend_restart: True.
- 최종 재연결 websocket_after_backend_restart: True.
- Windows in-app 브라우저에서 공통 지도 및 두 개별 지도 전환을 확인했다. 브라우저 오류 로그는 최종 확인 시 비어 있었다.

### 작업 중 오류와 해결

1. 큰 파일을 하나의 Windows 명령행으로 전달해 길이 제한 오류가 났다. 실행 전 실패했으며 파일별로 나눠 작성했다.
2. PowerShell에서 PATH 문자열이 확장돼 export 오류가 났다. 빌드 스크립트와 명시적 Linux PATH로 분리해 재실행했다.
3. MapView JSX 괄호 누락으로 TypeScript 빌드가 실패했다. 해당 닫는 괄호만 수정 후 빌드가 통과했다.
4. 시스템 pytest 6.2.5의 플러그인 자동 로드가 새 anyio pytest 플러그인의 _pytest.scope를 찾지 못했다. 테스트 실행에만 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1을 적용해 기존 pytest 설치를 유지했다.
5. rclpy Node.executor는 weakref 속성이다. 새 executor를 여기에만 할당해 강한 참조가 없어져 시작 시 None이 됐다. 별도 self.ros_executor로 소유하도록 수정했다. 실제 서버 시작과 재시작을 확인했다.
6. TestClient의 WebSocket 기본 testserver Host가 TrustedHost 검사에 거절됐다. 테스트 URL을 ws://localhost/ws로 명시했다. 운영 Host 검사를 완화하지 않았다.
7. 영상 만료 시 503 응답을 무조건 실패로 보던 시험을 수정했다. 실제 새 프레임 도착을 제한 시간 안에서 기다린 뒤 디코딩했다. 만료 프레임 거절 동작 자체는 유지했다.
8. Sandbox 기본 네트워크에서 Windows localhost 조회가 한 차례 접근 거부됐다. 승인된 로컬 실행 권한으로 동일 주소 재조회에 성공했다. 관리자 권한 설치나 시스템 설정 변경은 하지 않았다.
9. TestClient의 httpx 사용 deprecation 경고 1건이 남아 있다. 테스트 7개와 실제 HTTP·WS 실행은 통과했으며, 경고를 숨기지 않았다.

### 완료 상태와 미검증

- 현재 관제와 시뮬레이션 한 개를 실행 중으로 남겼다. IDLE이며 임무를 자동 시작하지 않는다.
- 이번 단계에 추가 로봇 알고리즘 수정은 없다. 이전 단계의 취소 재주행 수정도 그대로 유지했다.
- 전체 임무를 다시 완주하지 않았다. 이번 웹 시험은 TRANSIT 단계에서 짧게 통신과 취소를 검사했다.
- 웹에서 새 생존자 발견 후 지도·보고 목록 갱신, EXPLORE 중 Frontier·경로 표시의 실제 동작은 이번 짧은 시험에서는 미검증이다. 해당 토픽 연결과 변환 코드는 구현했으며 이전 로봇 시험 결과와 웹 검증을 혼동하지 않는다.
- 실제 하드웨어, 배터리, 넘어짐 후 자동기립, 외부 배포, 모바일 실기기 화면은 미검증이다.
- 백엔드 재시작 전 Action 결과 복원은 지원하지 않는다. 과거 결과를 생성하지 않는다.

증거: results/web_backend_smoke_01/backend_integration.json, websocket_frames.jsonl, ros_disconnect_check.json, final_ready_check.json, 지도 PNG 및 실제 카메라 JPEG.
사용법: web_control/README.md. 원격 저장소에 push하거나 기존 프로젝트를 덮어쓰지 않았다.


## 2026-12-04 — 관제 사이트 접속 복구

- 증상: Windows localhost:8000 연결 거부.
- 확인: manage.py status에서 backend와 sim 모두 running=false였다. 종료 경위는 확인하지 않았다.
- 조치: 기존 관리 스크립트 `python3 web_control/manage.py start`로 이 프로젝트의 두 서비스를 다시 실행했다.
- 검증: Windows에서 웹 루트 HTTP 200과 FIRES 페이지를 확인했다. /api/health의 backend=ok, ros_connected=true, RunMission·SetComm·GetSurvivors 준비 상태 true를 확인했다.
- 실제 /mission/state는 IDLE이다. 임무는 시작하지 않았다.
- 코드, 시스템 설정, 기존 프로젝트는 변경하지 않았다. 개발 기록만 추가했다.
- PC 또는 WSL 종료 후에는 서버를 다시 실행해야 한다. 부팅 자동 실행은 구성하지 않았다.


## 2026-12-04 — 발표 PC용 관제 전용 패키지

사용자가 발표 PC에 ROS2·Gazebo·로봇 프로젝트는 이미 준비되어 있고 관제 백엔드·웹만 없다고 명확히 했다.
전체 환경 이관 대신 관제만 설치·실행하는 패키지 fires_presentation_control.zip을 준비했다.

### 변경과 포함 범위

- 새 scripts/install_control_only.sh: 프로젝트 내부 venv에 관제 Python 의존성만 설치한다.
- 새 scripts/start_control_only.sh: 대상 ROS 작업 공간 setup.bash 및 ROS_DOMAIN_ID를 인자로 받거나 이미 설정된 ROS 환경을 사용한다.
- 새 scripts/check_control_environment.py, interface_schema.json: 실제 메시지·Action·Service 11종의 필드와 타입을 확인한다.
- backend/app.py의 Origin 허용 포트는 FIRES_WEB_PORT를 따르도록 조정했다. 기본은 기존 8000이다.
- 해당 Origin 조건 회귀 시험을 추가했다. 단위 시험 결과 8 passed, 기존 TestClient deprecation 경고 1건 유지.
- 빌드된 React 웹, 관제 backend, 잠긴 의존성, 오프라인 wheel 19개, 실행 안내와 SHA256SUMS를 포함했다.
- 패키지에는 Gazebo·로봇 소스, 시뮬레이션 실행 스크립트, manage.py, Node, 기존 PC의 venv를 넣지 않았다.
- 개발 PC의 사용자별 절대 경로가 패키지 텍스트 파일에 남지 않았는지 검사했다.
- 기존 로봇 환경, 사용자 실행 중 시뮬레이션과 기존 백엔드는 변경하거나 종료하지 않았다.

### 검증

- 원래 관제 폴더와 분리된 staging 폴더에서 --no-index와 포함 wheel만 사용해 venv 설치에 성공했다.
- 기존 로봇 작업 공간을 외부 인자로 source해 인터페이스 11종을 확인했다.
- 원래 8000 서버와 충돌하지 않게 8011에서 패키지의 실제 실행 스크립트로 기동했다.
- 초기 실시간 수신 대기는 시간 초과였다. 기존 8000 관제도 /clock_slow와 /mission/state가 약 617초 동안 수신되지 않은 상태임을 확인했다.
- 이를 패키지 연결 성공으로 기록하지 않았다. 기존 시뮬레이션의 재시작이나 임무 추가 실행은 하지 않았다.
- 범위를 관제 단독 실행·기존 ROS 검색·중단 상태 처리로 한정한 검사는 7개 항목 모두 통과했다.
- 기존 RunMission 서버 검색, 빌드된 웹 HTTP 제공, 설정 포트의 WebSocket Origin, 저장된 지도 토픽 3개 수신, 만료 시 임무 시작 503 차단, 잘못된 제어 형식 422 거절, 시뮬레이션 프로세스 추가 기동 없음 등을 확인했다.
- 검증을 위해 띄운 8011 관제 프로세스만 종료했다. 기존 8000 관제는 유지했다.
- 검사 도구에 남아 있던 'Gazebo 프로세스가 실행 중이어야 한다'는 조건은 관제 단독 검증 범위에 맞지 않아 제거했다. 실제 관측은 live_ros_connected=false로 그대로 보존했다.

### 사용 조건과 미검증

- 오프라인 패키지 대상은 Ubuntu 22.04 / WSL Ubuntu, x86_64, Python 3.10이다.
- 발표 PC의 기존 ROS 작업 공간과 실제 시뮬레이션의 ROS_DOMAIN_ID를 맞춰야 한다. 기존 스크립트가 내부에서 도메인을 무작위로 정할 수 있으므로 실행 로그의 값을 확인한다.
- 발표 PC에는 직접 접근하지 않았으므로 해당 PC에서의 실행과 실시간 데이터·제어 전달은 미검증이다. 발표 전 그 PC에서 짧은 리허설이 필요하다.
- 이번 이관 검증에서는 실시간 지도·영상 갱신을 재시험하지 않았다. 이전 개발 PC의 웹 통합 시험 결과와 구분한다.

결과물: fires_presentation_control.zip, PRESENTATION_CONTROL_README.md, PRESENTATION_VALIDATION.json.


## 2026-12-04 — 발표 패키지 자동 실행 스크립트

### 요청과 구현

ROS 경로와 도메인을 자동 확인하고 관제 웹까지 실행하는 start.sh를 발표 패키지에 추가했다.
실제 로직은 scripts/auto_start_control.py이며 기존 관제 전용 설치·실행기를 재사용한다.

- 같은 사용자로 실행 중인 husky_mission의 /proc/cmdline, environ, stat을 읽어 작업 공간·실제 도메인·시작 시각을 확인한다.
- mission_interfaces의 ament 인덱스에서 유효한 install/setup.bash를 찾는다. 경로를 하드코딩하지 않는다.
- 같은 환경의 래퍼와 노드 PID는 중복 후보에서 합친다. 서로 다른 환경은 사용자 선택을 받고 비대화형에서는 --pid를 요구한다.
- 후보가 없거나 선택된 PID가 종료·재사용되면 실행을 중단한다. 임의 경로·도메인을 추정하지 않는다.
- 선택한 노드의 ROS·DDS 네트워크 환경을 자식 관제 프로세스에만 적용한다. 호출 터미널이나 시스템 설정을 변경하지 않는다.
- 의존성이 없으면 포함된 wheelhouse로 관제 venv만 설치한다. ROS/Gazebo·로봇 노드는 설치·실행하지 않는다.
- HTTP 준비와 도메인을 확인한 뒤 브라우저를 연다. WSL은 Windows Chrome을 먼저 찾고 기본 브라우저로 대체한다.
- 포트가 사용 중이면 기존 서버를 종료하지 않고 안내한다. --port와 --no-browser 옵션을 제공한다.
- Ctrl+C·SIGTERM·SIGHUP 때 자신이 생성한 관제 자식만 정리한다. 로봇 프로세스에 신호를 보내지 않는다.

### 검증

- 기존 시험 8개와 새 자동 실행 시험 7개: 15 passed in 0.51s. 기존 TestClient deprecation 경고 1건 유지.
- 새 시험은 도메인 기본값 0, 중복 묶기·여러 후보 선택, PID 재사용, 잘못된 프로세스 이름 제외, ROS 환경 격리, Windows 브라우저 명령 구성, 다른 도메인 서버를 준비 완료로 오인하지 않는지를 검사했다.
- 원래 경로와 분리된 새 패키지 폴더에서 venv가 없는 상태로 start.sh를 실제 실행했다.
- 호출 환경의 ROS 설정을 제거하고 시작했지만 실행 중인 임무 노드에서 setup 경로와 도메인 71을 찾아 관제가 연결됐다.
- 최초 오프라인 설치, Node 없는 웹 제공, 도메인 일치, 기존 임무 노드 생존, 포트 충돌 거절, 준비 URL 출력, 종료 뒤 소유 포트 해제 등을 포함한 실동 검사 9항목이 통과했다.
- 검증 포트는 8011이며 기존 8000 서버와 로봇 프로세스는 종료하지 않았다. 테스트 관제는 SIGINT로 종료됐다(exit 130).
- 기존 ROS 시계가 갱신되지 않아 live_ros_connected=false였다. 이를 실시간 수신 성공으로 표시하지 않았고, 불필요한 시뮬레이션 재시작·임무 실행도 하지 않았다.
- 실동 검사는 --no-browser를 사용했다. 브라우저 실행 명령은 단위 시험만 수행했으며 발표 PC의 실제 Chrome 실행은 미검증이다.
- 발표 PC 자체에는 접근하지 않았으므로 그 PC에서 리허설이 필요하다. Docker 또는 다른 사용자로 실행한 ROS 자동 탐색은 검증 범위가 아니다.

### 패키지

새 fires_presentation_control_auto.zip과 기존 파일명 fires_presentation_control.zip을 동일한 자동 실행 포함 패키지로 갱신했다.
start.sh, 자동 탐색기, 기존 관제 전용 실행기, 빌드된 웹, 인터페이스 스키마, 오프라인 wheel 19개, README, 검증 결과와 SHA256SUMS를 포함한다.
개발 PC의 절대 사용자 경로, venv, 캐시, Gazebo·로봇 소스 및 시뮬레이션 관리자는 포함하지 않았다.
기존 로봇 소스는 이번 작업에서 변경하지 않았다.
