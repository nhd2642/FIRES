# 빌드와 단위 시험 재현용. Gazebo 전체 임무 실행은 확인하지 않았다.
#   docker build -t fires .
#   docker run --rm fires
FROM ros:humble-ros-base-jammy
SHELL ["/bin/bash", "-c"]

# README 의 apt 목록에서 ros-humble-desktop 만 뺀 것 (베이스 이미지가 ros-base)
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-humble-ros-gz ros-humble-ign-ros2-control \
      ros-humble-gazebo-ros ros-humble-gazebo-ros2-control \
      ros-humble-nav2-bringup ros-humble-slam-toolbox ros-humble-robot-localization ros-humble-ros2-control \
      ros-humble-ros2-controllers ros-humble-xacro ros-humble-joint-state-publisher ros-humble-joint-state-broadcaster \
      python3-colcon-common-extensions python3-opencv python3-matplotlib python3-pytest git build-essential \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /root/ros2_hw
COPY code code
COPY ws/person_ai_models ws/person_ai_models
RUN ln -s ../code/ros2_hw_gz_src ws/src \
 && cd ws && source /opt/ros/humble/setup.bash && colcon build --symlink-install

CMD ["bash", "-c", "source /opt/ros/humble/setup.bash && source ws/install/setup.bash && cd ws/src && (cd comm_relay && python3 -m pytest -q -p no:cacheprovider) && (cd terrain_perception && python3 -m pytest -q -p no:cacheprovider)"]
