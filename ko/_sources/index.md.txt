# 재난 탐색 시뮬레이션 문서

재난 탐색 시뮬레이션의 통합 문서입니다. 튜토리얼, 개념, How-To 가이드, 레퍼런스, 서비스 설계, 시험 결과를 한 곳에 모았습니다.

[Gazebo Sim](https://gazebosim.org/) 위에 만든 재난 현장에서 **로봇 세 대가 한 팀으로** 움직입니다.

- **Husky (Clearpath A200)** 는 바퀴 로봇입니다. 도로를 따라 각 건물 세트 앞 주차점까지 자율주행하고, 임무 단계를 정하며, A1 이 찾은 사람을 모읍니다.
- **A1 두 대 (`a1_1`, `a1_2`)** 는 [CHAMP](https://github.com/chvmp/champ) 보행 제어기로 걷는 사족 로봇입니다. 이동할 때는 Husky 뒤 자기 자리를 따라가고, 도착하면 남쪽(`a1_1`)·북쪽(`a1_2`) 건물에 들어가 프런티어 탐색으로 지도를 만듭니다.
- 사람(마네킹)을 카메라로 찾으면 1 초 멈추고 위치를 Husky 에 보냅니다. Husky 와 통신이 끊기면 지나온 길을 되짚어 돌아옵니다.

전체 임무(세트 4개 + 공동 건물, 사람 11명)는 시뮬 시간 약 880~1,130 초, 실제로는 약 50 분 걸립니다. 최종 설정을 10 회 반복했을 때 **9 회 성공, 사람 110 명 중 109 명을 1 m 안으로 발견, 넘어짐 0** 이었습니다 ({doc}`results/test_results`).

![임무 배치도](../images/mission_layout.png)

## 이 사이트 사용법

- {doc}`tutorials/index`: 설치부터 첫 임무 실행, 결과 읽기까지 따라 하며 배웁니다.
- {doc}`concepts/index`: 왜 이렇게 설계했고 안에서 어떻게 동작하는지 설명합니다.
- {doc}`how_to/index`: "이걸 하려면 어떻게 하지?"에 답합니다.
- {doc}`reference/index`: 패키지, 노드, 토픽, 인터페이스, 파일 형식을 찾아봅니다.
- {doc}`service/deployment`: 제안하는 생존자 탐색 서비스와 실제 구현 설계입니다.
- {doc}`results/index`: 반복 시험 수치, 남은 한계, 개발 이력입니다.
- {doc}`contributing/docs_guide`: 이 사이트를 고치고 빌드하는 방법입니다.

## 목차

```{toctree}
:maxdepth: 2
:includehidden:
:titlesonly:

tutorials/index
concepts/index
how_to/index
reference/index
서비스 설계 <service/deployment>
results/index
contributing/docs_guide
```

## 처음이라면 이 순서로

1. {doc}`getting_started/overview` — 무엇이 어떻게 움직이는지 5 분 개요
2. {doc}`service/deployment` → {doc}`reference/interfaces` — 어떤 서비스이고 어떻게 요청하는지
3. {doc}`getting_started/installation` → {doc}`getting_started/quickstart` — 설치하고 임무 한 번 돌리기
4. {doc}`tutorials/reading_results` — 결과 폴더 읽는 법
5. {doc}`concepts/architecture` — 노드와 토픽이 어떻게 이어지는지
