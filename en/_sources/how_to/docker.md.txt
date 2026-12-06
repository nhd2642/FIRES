# Check the build and unit tests with Docker

You can reproduce the package build and unit tests on a machine without ROS 2. All you need is Docker.

## Run

```bash
git clone https://github.com/nhd2642/FIRES.git
cd FIRES
docker build -t fires .
```

```bash
docker run --rm fires
```

The first block installs the dependencies on top of `ros:humble-ros-base-jammy` and builds the workspace. The second command runs the unit tests.

## What was verified

| Item | Result |
| --- | --- |
| colcon build | 16 packages |
| Unit tests | 95 passed (`comm_relay` 77, `terrain_perception` 18), also with the network cut off |
| First build time | about 19 minutes (the development laptop; depends on the network) |
| Image size | about 5.6 GB on disk |

:::{warning}
Running the full Gazebo mission inside the container has **not been verified**, and neither has Docker Desktop for Windows. For the full mission, install as described in {doc}`../getting_started/installation`.
:::
