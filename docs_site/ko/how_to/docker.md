# Docker 로 빌드와 단위 시험 확인하기

ROS 2 를 설치하지 않은 컴퓨터에서도 패키지 빌드와 단위 시험을 재현할 수 있습니다. Docker 만 있으면 됩니다.

## 실행

```bash
git clone https://github.com/nhd2642/FIRES.git
cd FIRES
docker build -t fires .
```

```bash
docker run --rm fires
```

첫 줄 묶음은 `ros:humble-ros-base-jammy` 위에 필요한 패키지를 설치하고 워크스페이스를 빌드합니다. 둘째 명령은 단위 시험을 실행합니다.

## 확인한 범위

| 항목 | 결과 |
| --- | --- |
| colcon 빌드 | 16 개 패키지 |
| 단위 시험 | 95 개 통과 (`comm_relay` 77, `terrain_perception` 18), 네트워크를 끊고도 통과 |
| 첫 빌드 시간 | 약 19 분 (개발에 쓴 노트북, 네트워크에 따라 다름) |
| 이미지 크기 | 디스크 약 5.6 GB |

:::{warning}
컨테이너 안에서 Gazebo 전체 임무를 돌리는 것은 **확인하지 않았습니다.** Windows 용 Docker Desktop 에서도 확인하지 않았습니다. 전체 임무는 {doc}`../getting_started/installation` 대로 설치해 실행하세요.
:::
