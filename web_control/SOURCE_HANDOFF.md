# 프런트엔드 원본 및 검증 이력 인계 — 2026-12-06

## 1. 전달 파일

fires_web_control_source_complete.zip은 frontend/src/, frontend/public/, index.html, package.json, package-lock.json, vite.config.ts, tsconfig.json을 포함한다. node_modules, venv, Node 바이너리, 캐시는 제외했다. backend/, scripts/, tests/도 포함해 수정과 시험에 필요한 관제 코드를 함께 전달한다.

원본을 임시 디렉터리에 복사해 다시 빌드했으며 기존 발표 패키지의 dist/assets/index-D4UVAicG.js와 SHA256이 일치했다.
SHA256: a552fe76d49db82040f144d90b83140e7ddb61195d51f4d6b51091ddae95fccb

## 2. 런타임과 빌드

- Node v22.23.5 (Linux x86_64), npm 10.9.9
- Vite 7.3.8. 정확한 의존성은 package-lock.json 참고.
- Node를 PATH에 준비한 뒤 아래 명령을 실행한다. 프런트엔드 빌드 자체는 ROS source가 필요 없다.

```bash
cd fires_web_control/frontend
npm ci
npm run build
```

npm run build는 tsc -b && vite build를 실행하며 frontend/dist를 갱신한다. 재빌드 검증 로그는 REBUILD.log, 출처 정보는 BUILD_PROVENANCE.json에 있다. scripts/build_web.sh는 개발 PC의 .tools/node/bin 배치를 전제로 하므로, 다른 PC에서는 위 명령을 직접 사용하면 된다.

## 3. 15 passed의 테스트 파일

- tests/test_backend.py: 8개
- tests/test_auto_start.py: 7개
- tests/web_smoke.py: 실제 연결 검사 도구. 위 15개 단위 시험에 포함되지 않는다.
- tests/validate_auto_presentation.py, tests/validate_presentation_bundle.py: 당시 패키지 검증 도구 원본. 개발 PC의 절대 경로와 기존 프로세스를 전제로 하므로 다른 PC에서는 경로·조건을 조정해야 한다.

기존 ROS Humble 및 mission_interfaces 워크스페이스를 source하고 관제 venv를 설치한 환경에서:

```bash
cd fires_web_control
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest tests/test_backend.py tests/test_auto_start.py -q
```

2026-12-06 개발 PC 재검사: 15 passed, 1 warning in 1.47s. 경고는 기존 Starlette TestClient/httpx deprecation이다. 자동 실행 검사의 Windows 브라우저 명령은 모의 호출로 검사하므로 실제 Chrome 실행 성공을 의미하지 않는다.

## 4. Git 출처

- remote: https://github.com/nhd2642/FIRES.git
- 로컬 기반 HEAD: 4e685f6d908d68e85bed23efcaf2eb27e2e02b18
- 로컬 브랜치: feature/web-control
- 주의: 관제 코드는 로컬 미커밋 파일이다. 위 커밋에는 현재 전달하는 웹 구현이 없다. 원격 업로드도 하지 않았다. 현재 remote에서 해당 과거 커밋을 가져올 수 있는지는 이번에 검증하지 않았다.
- 웹 수정에는 이 소스 ZIP을 사용한다. .git은 포함하지 않았다.

## 5. VALIDATION.json의 생성 환경과 의미

개발 PC인 Windows 사용자(이름 생략)의 WSL Ubuntu-22.04에서 생성했다. 저장소는 /home/USER/ros2_hw_web_20261130이며 Python 3.10, ROS2 Humble, ROS_DOMAIN_ID=71을 사용했다. 발표 PC에서 생성한 결과가 아니다.

발표 패키지 자동 실행 검증은 별도 임시 패키지 폴더에서 호출 터미널의 ROS 환경을 제거하고 bash start.sh --port 8011 --no-browser를 실행했다. 실행 중인 husky_mission의 /proc 환경에서 setup 경로와 도메인을 찾고, 오프라인 의존성 최초 설치, HTTP 제공, 도메인 일치, 포트 충돌 거절, 관제 종료 후 기존 로봇 프로세스 보존 등을 검사했다. 최종 JSON은 tests/validate_auto_presentation.py와 패키지 마무리 단계에서 기록한 메타데이터로 만들어졌다. 원래 발표 패키지의 VALIDATION.json 내용은 이 소스 ZIP의 PRESENTATION_AUTO_VALIDATION.json에 보존했다.

당시 기존 시뮬레이션 시계가 갱신되지 않아 live_ros_connected=false였다. 이 실행은 실시간 ROS 연결 성공 증거가 아니다. 15 passed는 단위 시험 결과이고, 별도의 자동 실행 실동 검사는 9항목이다.

그 이전 개발 PC에서는 실제 Gazebo와 관제의 연결 시험을 수행했다. 보존된 backend_integration.json의 12개 검사는 모두 true이며 실제 지도 3개, 카메라 2개, WebSocket 이동 수신, Action 시작·취소 결과, SetComm 단절·복구 전달, GetSurvivors 응답, 재접속을 포함한다. 관측 Husky x는 5.280m에서 5.692m로 변했다. 원본 기록은 evidence/ 및 DEVELOPMENT_LOG.md에 포함했다. 이번 2026-12-06 작업에서는 시뮬레이션을 새로 실행하지 않았다.

웹 시험에서 새 생존자 발견에 따른 지도·보고 갱신, EXPLORE 단계 Frontier 표시, 발표 PC 실행, 실제 Chrome 자동 열기는 미검증이다. 앞선 로봇 단독 임무 시험과 웹 시험을 구분해야 한다.

## 6. Dockerfile.ci / local/ubuntu:jammy

이번 작업의 저장소와 Windows 작업 폴더에서 Dockerfile.ci를 찾지 못했다. 이번 관제 개발·빌드·검증은 Docker가 아니라 WSL에서 직접 실행했다. local/ubuntu:jammy를 만들거나 사용한 기록도 확인되지 않았다.

따라서 해당 Dockerfile의 작성자, 실행 장소, 베이스 이미지 제작 방법은 확인할 수 없다. 현재 전달 소스에는 Dockerfile.ci가 없다. 그 파일과 이미지 제작 기록은 해당 파일을 전달한 사람에게 확인해야 한다.
