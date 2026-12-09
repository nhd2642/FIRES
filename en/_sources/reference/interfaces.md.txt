# Mission interfaces (mission_interfaces)

The **user-facing interfaces** of the survivor search service are defined by the team in the package `mission_interfaces`.
This page alone is meant to be enough to request a mission, watch its progress and get the result.

| Kind | Name | Type | Provided by | What it does |
| --- | --- | --- | --- | --- |
| action | `/husky/run_mission` | `mission_interfaces/action/RunMission` | husky_mission | mission request → progress feedback → survivor list result. Cancellable |
| service | `/husky/set_comm` | `mission_interfaces/srv/SetComm` | husky_mission | turn the Husky-A1 link on/off (comm-loss test) |
| service | `/husky/get_survivors` | `mission_interfaces/srv/GetSurvivors` | husky_mission | query survivors confirmed so far (all or per set) |
| topic | `/mission/state` | `mission_interfaces/msg/MissionState` | husky_mission | mission phase, set, zones, comm (1 Hz, latched) |
| topic | `/husky/survivor_report` | `mission_interfaces/msg/SurvivorReport` | survivor_detector (A1) | one survivor found |
| topic | `/husky/survivors` | `mission_interfaces/msg/SurvivorList` | husky_mission | confirmed survivor list (latched) |

Parts that are hard to build ourselves, such as path planning and following, use open source: `nav_executor` calls the Nav2
actions `ComputePathToPose` and `FollowPath` and the service `GetCostmap`. What goes in and comes back is in the [Nav2 section](#nav2-actions-and-service-called-by-nav_executor) below; the exploration flow is in {doc}`../concepts/exploration`.

## Flow

```text
user ──RunMission goal {num_sets}──▶ husky_mission ──/mission/state (TRANSIT, EXPLORE, ...)──▶ A1 nodes
  ▲                                     │  ▲
  │◀──feedback 1 Hz {state, found, expected}  └── /husky/survivor_report ◀── survivor_detector (A1 camera)
  │◀──result {success, survivors, ...}──┘
  ├──SetComm {enabled}──▶ husky_mission (comm 0/1: A1s return, Husky stops)
  └──GetSurvivors {set_name}──▶ husky_mission (people found so far)
```

1. Start the simulation and robot nodes. To request the mission yourself use `START=0 bash src/comm_relay/tools/run_mission.sh` ({doc}`../tutorials/gui_manual_start`; set your terminal's `ROS_DOMAIN_ID` to the value the script prints). `husky_mission` waits in `IDLE`.
2. Sending a `RunMission` goal runs, per set, `TRANSIT` (Husky drives, A1s follow) → `EXPLORE` (both A1s explore their zones) → next set once both are back at their exploration start.
3. When an A1 finds a person a `SurvivorReport` arrives; `husky_mission` merges reports within 3.0 m into one person and publishes a `SurvivorList`.
4. After the requested sets the phase becomes `DONE` and the action result carries the survivor list.

## Reading the result

`found` and the survivor list count **merged reports**, so they can differ from the real number of people: a person placed more than 3.0 m off is counted twice, and two people within 3 m become one (exactly 11 in the 2 full runs after M1, {doc}`../results/limitations`). Do not conclude "everyone found" from `found >= expected` alone; check the positions.

## action: RunMission

```text
# goal
uint32 num_sets                 # number of sets to run (0 = from the start set to the end). The start set is chosen when the sim is launched (start_set)
---
# result
bool success                    # all requested sets finished (false if cancelled or stopped)
string message
mission_interfaces/SurvivorList survivors
uint32 found                    # survivors found
uint32 expected                 # configured survivors in the finished sets
float32 duration                # mission duration, sim seconds
---
# feedback (every 1 s)
mission_interfaces/MissionState state
uint32 found
uint32 expected                 # configured survivors in the sets started so far
```

- Accepted only once, in `IDLE`. Requests while running or after `DONE` are rejected; relaunch the sim to run again.
- Cancelling ends the mission on the spot (`DONE`, robots stop exploring); the goal status is `CANCELED` and `success` = false.

```bash
ros2 action send_goal --feedback /husky/run_mission mission_interfaces/action/RunMission "{num_sets: 0}"
```

## service: SetComm

```text
bool enabled                    # true = comm on (default), false = off
---
bool success
string message
```

Turning it off stops the A1 heartbeat (`/<ns>/comm_status`). After 1 s the A1s walk back to this set's exploration start and the
Husky stops. Turning it on resumes the phase; people found while cut off are reported then ({doc}`../tutorials/comm_loss`).

```bash
ros2 service call /husky/set_comm mission_interfaces/srv/SetComm "{enabled: false}"
ros2 service call /husky/set_comm mission_interfaces/srv/SetComm "{enabled: true}"
```

## service: GetSurvivors

```text
string set_name                 # empty = all, a set name (set1 ...) = only inside that set's zones
---
bool success                    # false for an unknown set name
string message
mission_interfaces/SurvivorList survivors
uint32 expected                 # configured survivors in that scope
```

```bash
ros2 service call /husky/get_survivors mission_interfaces/srv/GetSurvivors "{set_name: set2}"
```

## msg: MissionState (`/mission/state`)

```text
string phase                    # IDLE / TRANSIT / EXPLORE / REGROUP / DONE (also defined as PHASE_* constants)
int32 set_index                 # current set number (order of sets in mission.yaml, from 0)
string set_name                 # set1 / set2 / set3 / set4 / common
mission_interfaces/Zone[] zones # filled only in EXPLORE and REGROUP
bool comm                       # Husky-A1 link
```

`Zone` = `string robot`, `float64 x_min, x_max, y_min, y_max` (world = `shared_map` coordinates, m): the rectangle each robot explores.
The A1-side nodes (`a1_follower`, `nav_executor`, `return_relay`, `frontier_detector`, `frontier_comm_filter`, `goal_assigner`, `terrain_node`)
decide what to do from this message alone. Phase meanings: {doc}`../concepts/mission_state_machine`.

## msg: SurvivorReport (`/husky/survivor_report`)

```text
std_msgs/Header header          # frame_id = map (that robot's TF tree map, origin = its spawn, axes = world)
string robot                    # a1_1 / a1_2
uint32 id                       # survivor number within that robot
geometry_msgs/Point position    # survivor position (m)
float32 score                   # detection score 0-1
float32 delay                   # sim seconds from detection to report (grows while the link is down)
```

## msg: SurvivorList (`/husky/survivors`, service and action results)

```text
std_msgs/Header header          # frame_id = world
geometry_msgs/Point[] people    # survivor positions (world, m)
```

## Nav2 actions and service (called by nav_executor)

Path planning and following are left to the Nav2 servers; `nav_executor` decides when to request what and how to handle the result.
The types are the ROS 2 Humble `nav2_msgs` types as is. The tables below show **which fields FIRES actually fills in and reads**.

| Kind | Name | Type | Server | When it is called |
| --- | --- | --- | --- | --- |
| action | `/<ns>/compute_path_to_pose` | `nav2_msgs/action/ComputePathToPose` | Nav2 planner_server (`GridBased` = NavFn, A* off) | for every goal, planning only |
| action | `/<ns>/follow_path` | `nav2_msgs/action/FollowPath` | Nav2 controller_server (`FollowPath` = MPPI) | to follow a planned path, and to follow the path walked so far backwards when planning home keeps failing |
| service | `/<ns>/global_costmap/get_costmap` | `nav2_msgs/srv/GetCostmap` | Nav2 global costmap | before planning, to check whether the goal lies in the obstacle inflation area (`goal_refine` True) |

### action: ComputePathToPose

```text
# goal
geometry_msgs/PoseStamped goal  # FIRES: goal received on /<ns>/nav_goal_local (map frame, after refinement)
geometry_msgs/PoseStamped start # FIRES: left empty
string planner_id               # FIRES: 'GridBased' (parameter planner_id)
bool use_start                  # FIRES: False = start from the current robot pose
---
# result
nav_msgs/Path path              # FIRES: read. Fewer than 2 points counts as a failure
builtin_interfaces/Duration planning_time   # FIRES: not read
---
# feedback: none
```

"Blacklist" in the tables below means `/<ns>/exploration_blacklist` (that robot only). goal_assigner does not give that goal to that robot for 60 s, and after 3 failures within 1 m of the same goal nav_executor refuses goals near it for 900 s.

When the result arrives, `nav_executor` checks the path itself.

| Result | What nav_executor does |
| --- | --- |
| server rejects the request | blacklist (`planner 거절`), next goal |
| status not SUCCEEDED, or fewer than 2 points | blacklist. After `nudge_after` (3) failures in a row at the same spot, nudge toward the most open side of the local costmap (0.3 m or more) |
| path passes a spot where the robot was stuck before (`closed_radius` 0.4 m) | blacklist (closed path) |
| path enters another robot's zone by more than `path_zone_margin` (0.15 m) | blacklist (not checked in the shared building, where the zones are the same) |
| otherwise | publish it on `/<ns>/nav_executor/path`; if the start of the path points more than 45° away, turn in place first, then FollowPath |

### action: FollowPath

```text
# goal
nav_msgs/Path path              # FIRES: the path above (map), or the path walked so far (odom)
string controller_id            # FIRES: 'FollowPath' (MPPI)
string goal_checker_id          # FIRES: 'general_goal_checker' (0.20 m arrival distance, any heading)
---
# result
std_msgs/Empty result           # no content. FIRES only looks at the result status (SUCCEEDED/ABORTED/CANCELED)
---
# feedback
float32 distance_to_goal        # FIRES: not read
float32 speed                   # FIRES: not read
```

While following, FIRES watches other topics instead of the feedback.

| Watch | Input | Action |
| --- | --- | --- |
| goal time | sim clock | over `goal_timeout` (90 s, 300 s for going home): cancel + blacklist |
| zero command | `/<ns>/cmd_vel_nav_test` (controller output) | Nav2 sends zero for `zero_cmd_time` (8 s): cancel + blacklist + escape/nudge |
| tilt | `/<ns>/imu/data` | `tilt_guard` (25°) for 1 s: cancel, stop, blacklist. Over 45°: fallen (FALLEN) |
| comm | `/<ns>/comm_mode` | anything but NORMAL: cancel, PAUSED (return_relay drives the return) |

| Result status | What nav_executor does |
| --- | --- |
| SUCCEEDED (exploration goal) | event `도착 x y`, publish `/exploration_visited` (1 m around it is not counted as frontier for the rest of the set) |
| SUCCEEDED (home) | `/<ns>/set_done` = set number, state DONE |
| ABORTED or other failure | blacklist. On the second following failure at the same spot (within 0.5 m), close that spot as a closed path and back off 1 m along the path walked so far; otherwise escape |
| CANCELED | nav_executor cancelled it because of a watch above or a comm loss. Nothing more |

### service: GetCostmap

```text
nav2_msgs/CostmapMetaData specs # FIRES: left empty (whole global costmap)
---
nav2_msgs/Costmap map           # FIRES: read. Raw cost 0-255, 255 = unknown
```

If the goal cell cost is `goal_max_cost` (127) or less, or unknown (255), the goal is kept. Otherwise it is moved to the nearest such cell within `goal_refine_radius` (0.5 m); if there is none, the goal is blacklisted. If the costmap cannot be read, planning goes ahead without refinement.

## Using it from Python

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

`run_mission.sh` starts the mission with the same action and saves feedback and result to `action.log` in the result folder.
The comm test (`COMM_OFF_AT`) has `mission_watch.py` call the `SetComm` service.
