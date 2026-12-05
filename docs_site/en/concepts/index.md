# Concepts

Concept pages explain **why things are built this way and how they work inside**. They focus on principles and design reasons, including the evidence behind decisions changed during testing, rather than commands.

- {doc}`Architecture <architecture>`: How packages, layers, nodes and topics connect; startup order.
- {doc}`Mission state machine <mission_state_machine>`: IDLE → TRANSIT → EXPLORE → REGROUP → DONE, set completion and comm rules.
- {doc}`World & layout rules <world_layout>`: Road, sets, common building; layout rules from testing and why.
- {doc}`Transit: Husky drive & A1 follow <transit_following>`: Lidar steering, Husky pose estimation, following the Husky in view, pose correction.
- {doc}`Exploration: SLAM to Nav2 <exploration>`: Map merge, frontiers, goal assignment, executor failure handling, Nav2 settings.
- {doc}`Terrain perception <terrain_perception>`: Finding steps and slopes with a depth sensor and feeding them to the costmap.
- {doc}`Person detection <survivor_detection>`: YOLOv4-tiny detection, locating with box height and lidar.
- {doc}`Comm, return & arbitration <communication_return>`: Heartbeat, breadcrumb return, velocity command priorities.
- {doc}`Frames & time <coordinates_time>`: world / map / odom, the shared map, sim time and /clock_slow.
- {doc}`A1 locomotion (CHAMP) <locomotion>`: CHAMP gait controller, sensors, gait settings.

```{toctree}
:hidden:
:maxdepth: 1

architecture
mission_state_machine
world_layout
transit_following
exploration
terrain_perception
survivor_detection
communication_return
coordinates_time
locomotion
```
