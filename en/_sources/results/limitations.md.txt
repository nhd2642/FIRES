# Known Limitations

The limitations known today, written down plainly. Use this as a starting point when choosing new work.

## Reproducibility

:::{warning}
**The sample is small and there is one map.** 9 of 10 repeat runs of the final setup succeeded (one-sided 95% lower bound 61%). All were simulation runs on the one map used for tuning with the same starting conditions, so performance elsewhere is unknown.
:::

## Position

- **SLAM drift within a set.** An A1 map can drift even within one set (DWB era `a1_1`: up to 0.97 m in set 1, 0.99 m in the common building; 4 MPPI full missions: max 0.23-0.72 m; 2 after S3: 0.28-0.50 m; 2 with W1: 0.25-0.96 m, the 0.96 m in the common building, a1_2; 2 after R1: 0.16-0.26 m in the common building). R1 only aligns the heading to odom at set start, so drift within a set remains (heading error |median| while not turning 0.56-0.82°).
- **SLAM offline replay is not reproducible.** Replaying the same bag with the same settings 8 times through `slam_replay.py` gave max errors of 0.97-4.03 m, so it could not be used to compare SLAM parameters. The cause was not found. It is re-aligned to the Husky on every set arrival, but drift that builds up inside a set stays, so zone rectangles and reported person positions can be off by that much.
- **HOLD position offset.** The spot where a robot stops after a comm loss is odom based and can be away from the explore start (latest run 0.85 m).
- **Slip when turning in place on a slope.** One turn in place on the slope slides the body about 0.5 m (0.1 m on the flat). Leg odom does not see it; SLAM corrects it with a scan every 0.5 s (S3). The slip itself was not reduced.
- **Drift while walking in place.** When an A1 is blocked and walks in place, leg odom keeps advancing and the SLAM position drifts. The cause is not fixed; it is avoided by removing trap features from the layout and re-aligning to the Husky every set.

## Following & exploration

- **Following failures at narrow doors and corridors.** With MPPI, "no progress" failures dropped to 0-3 per run, but path-following failures at narrow doors and corridors remain. After 3 failures at the same place the set gives it up, so the mission continues but people in that room are missed.
- **A dead-end closure can block the only way in.** After two following failures at the same place, the dead-end recovery closes that spot; if it is the only corridor into an inner room, that room is given up (set 4 south 1.2 m L-shaped corridor — why a person was missed in the 11-20 N1 runs). Nothing reopens a closed spot.
- **MPPI compute load.** 8,474-9,868 "control loop missed its desired rate" warnings per run in the 10 repeat runs of the final setup (10 Hz wall clock, with batch size cut to 1000). The results come from an Intel Core Ultra 5 226V (8 cores), WSL2 with 7.5 GB, load average about 24 during the sim, with Gazebo cameras drawn by the software renderer (swrast). Some parts are tied to the wall clock, so behavior may differ somewhat on a faster PC.
- **Return failure.** If an A1 can't get back after 8 attempts, it reports the set done where it is. The Husky then waits for it in the next transit. It happened in 3 full missions, in the common building center room (1.6 m east doorway, a person in the middle) and the set 2 south hall (1.6 m between pillars), both below the layout rules. Since 2026-11-19 the PASS verdict counts it as FAIL.
- **The 90 s tail.** Many sets end not with 0 frontiers but with "no reachable goal for 90 s" (frontiers within 0.4 m of obstacles remain) → up to 90 s more per set.
- **A1s blocking each other and coming close (what remains after P1).** Before P1 (2026-11-29) the lidar barely saw the other robot and the footprints overlapped in 5 of 7 full missions. Now the other robot is marked in the local costmap; overlaps became rarer, but 2 of the 14 runs after P1 had one each. The cost is mutual blocking: in one run they made no headway for about 22 s at 0.75-0.82 m, until both abandoned their goals on progress failure (in a narrow door an exploration goal can be lost). They also passed once at 0.43 m (about 2 cm gap). Turning in place, escape moves and the global path still ignore the other robot, and accuracy is bounded by the two SLAM position errors. Comm loss (no position of the other robot) was not tested (`docs/experiments/P1_근접대책_기준.txt`, Korean).

## Person detection

- **Position error.** The range estimate is sometimes off by more than 2 m. In the 10 repeat runs one person was reported 1.24 m off, which failed that run.
- **Camera field of view.** A person is found only once inside the camera's field of view (about ±52°). If the body faces elsewhere while passing or stopping, a person can be missed at close range (confirmed outside the view at 0.63 m in a G2 run). Exploration ends when the (lidar) map is complete; what the camera has seen is not tracked.
- **The person range estimate can be wrong.** Two reports of the same person can be 1.6-2.6 m apart, so `husky_mission` merges reports within 3.0 m into one person (M1, 2026-11-30; with 1.5 m before it, 9 full missions gave 11-13 reports for 11 people, the 2 runs after it gave 11). In exchange, **two people within 3 m are counted as one** (the value fits this map, closest two people 5.95 m apart). Errors above 3 m still count twice, and the averaged position can be more than 1 m off. In the analysis of the runs before P1 (2026-11-28), most errors were 1-3 m, mostly at 4.5 m or farther.
- Holding reports while disconnected and sending them later has few cases: 4 reports in the simulator (1 with the current `SetComm` service), all 4 delivered right after the link came back.
- Comparison with the configured person count is by count, so extra reports can mark "all found" early (set completion is decided only by both A1s returning).

## Scope

- Tested in simulation only. What a real deployment needs is listed in {doc}`../service/deployment`.
- Sets 1-3 and the common building are easier than the original map (corridors at least 2 m, ramps 8° humps without side edges); set 4 is the one place that breaks the rules. This mission structure was not run on the original `disaster.world`.
- The map merge assumes known spawn poses (it is not map registration).
- Walking on slopes was not measured separately. The 8° humps were crossed many times in mission runs without falls.
- No dedicated test re-checked `odom_scaler` after the change to 1.125. In one gait test run for another purpose on 2026-11-19 (0.1-0.4 m/s), the straight-line odom error was 0.0 %.

## Operations

- Sometimes Nav2 doesn't come up (since 2026-11-27 20:53, 2 of 28 runs restarted it automatically, 4 restarts in total, and no run ended without it; it also happened earlier, but restarts were not recorded then; cause not checked). `run_mission.sh` restarts only Nav2 up to twice, then the whole stack once (startup test: 10 of 10 came up on the first try).
- In one run `a1_2`'s odom TF stopped right after startup and the A1s never moved (2026-11-30, cause not checked). Nothing ends such a run early, so it went on to the 6,000 s sim limit (about 5.6 hours). Check that both A1s are moving a few minutes after the start.
- Runs with the GUI on were only partly tested (e.g. set 1 passed on 2026-12-06), and typing directly into the `husky_mission` terminal was not tested (mission requests were tested only via the `RunMission` action, comm 0/1 only via the `SetComm` service — 2026-11-27 C2 PASS; sending held reports was seen once on 2026-11-28).

## Manhattan-world assumptions

A few simplifications assume orthogonal, axis-aligned walls. They fit this map but could cause problems on general maps.

| Where | Assumption | Breaks when | Way to generalize |
| --- | --- | --- | --- |
| goal_assigner BFS | grid step distance | overestimates diagonals, favors axis directions | 8-way BFS or Nav2 path length |
| zones | axis-aligned rectangles | buildings at an angle | polygon zones or path-distance partitioning |
| map merge | known spawn poses | start positions change | map registration (scan matching) |
| turn first | map and odom share orientation | large SLAM rotation corrections | compute from the map → base TF |


## Impact, cause, response at a glance

Each limitation is listed as impact in the final 10 runs, verified cause, and response. "Unconfirmed" means the cause was not verified; "no problem" comes with the reason. Every response is **planned and not yet implemented**.

### Behavior and performance

| Limitation | Impact in the final 10 runs | Verified cause | Response (planned) |
| --- | --- | --- | --- |
| Narrow door/corridor following | All 10 missions finished. 6 closed paths, 4 "failed to make progress", 16 blacklistings; 0 goals abandoned after 3 failures (per log). Most in run 8 | Repeated failure at one spot is handled by closing the path / blacklisting (seen in logs). Which of door width, gait width, MPPI speed limit dominates is unconfirmed | Door-width pass tests to isolate the cause, then choose a fix |
| Person position error (depth estimate) | 109 of 110 within 1 m; one at 1.24 m (the failed run). 29 of 157 A1 handoffs exceeded 1 m (approximate) but the merged list kept 1 | Depth is estimated from box height and a 2.0 m reference height. Run 8's first report was off by about 2.3 m | Weight reports seen from closer; hold and re-observe when the LiDAR point disagrees with the depth |
| Time tail | Median 920 s, only run 8 at 1,132 s (common building 383 s vs 196-326 s) | Run 8 had the most blacklistings (5) and failed-progress events (3). Causation unconfirmed | Repeat the scene to see whether it reproduces |
| A1 blocking each other | 2 of 10 runs overlapped; missions finished | Goals within 3 m are penalized apart; nothing prevents blocking in a narrow passage (presumed) | Consider a shared passage-occupancy rule |

### Design

These are risks when changing code, not current errors. Changing the structure changes the final setup, so repeat tests are needed afterwards.

| Limitation | Impact in the final 10 runs | Verified cause | Response (planned) |
| --- | --- | --- | --- |
| 3 overlapping responsibilities | No problem: all 13 comm tests started returning at 1.0-1.1 s; 0 return failures | The same judgment is made in several nodes, so fixing one place can diverge; hidden because the tested settings did not change | Single source for comm_mode; one place for zone filter and point removal |
| 2 layer violations | No problem: no failure in the 9/10 caused by this structure | Layer rules were broken so dependencies are not one-way | Move subscriptions/publishers to the proper layer |
| nav_executor 866 lines | No effect | Recovery rules were added during testing; ROS-side glue is only tested in simulation | Split into goal selection, recovery and following; move decision logic into ROS-free files with unit tests; keep only topic and action wiring in the node (see ⑤ below) |
| husky_mission with 3 roles | No effect | One-writer-per-topic rule kept phases, tally and merge together | Move tally and merge out, keep one `/mission/state` writer |


#### Design limits in detail: where things overlap and how to fix them

Each row of the table above, in terms of the actual nodes, topics and values. The values currently agree, so behavior is correct, and the one failure in the final 10 runs was not caused by this structure. The risk is that changing a setting in only one place makes nodes judge the same situation differently.

**① Comm-loss detection (2 nodes).** Today `return_relay` (`return_logic.py`) and `survivor_detector` each compute "did a `/<ns>/comm_status` heartbeat arrive within `comm_timeout` (1 s, sim time)?". Fix: decide only in `return_relay`; `survivor_detector`, like `nav_executor`, subscribes only to the result `/<ns>/comm_mode` (WAIT · NORMAL · RETURNING · HOLD · STOPPING, latched).

**② Zone filter (4 places).** Four nodes check the same frontier points with different margins.

| Node | Check | Margin |
| --- | --- | --- |
| `frontier_detector` | turns cells outside the zone into obstacles | 0 |
| `frontier_comm_filter` | drops frontiers outside the zone | `margin` 0.3 m |
| `goal_assigner` | frontier point / goal cell | 0 / `zone_goal_margin` 0.3 m |
| `nav_executor` | re-checks the received goal | `goal_margin` 0.2 m |

Fix: `frontier_detector` shrinks the zone by 0.3 m and cuts once; remove the zone check in `frontier_comm_filter` and the frontier-point check in `goal_assigner`. The remaining goal-cell check (needed because a goal can move up to 0.65 m from its frontier) and the final check in `nav_executor` use one function, `mission_logic.in_rect`, with the same margin passed from launch. After the change, compare the frontier counts in the `frontier_comm_filter` log and the goal assignments with the previous runs.

**③ Other-robot points (2 places).** `scan_ready_relay` puts body-sized points and a clearing circle at the other robot's position into the local costmap (`/<ns>/peer_obstacles`); `terrain_hazards` removes cells within 0.8 m of the other robot from its terrain memory. Both subscribe to `/husky/pose` · `/<ns>/pose_shared` and compute separately. Fix: one shared module for the list of other-robot positions and the radius computation.

**④ Layer-skipping links (2).**

- L1 `terrain_hazards` subscribes directly to L4 `/mission/state` to see whether the phase is EXPLORE · REGROUP (the same test also exists in `return_relay`).
- The perception node `survivor_detector` publishes the 1 s stop on `/<ns>/cmd_vel_hold` itself, so `nav_executor`, which owns driving, does not know about the stop (its goal timer keeps running).

Fix: `nav_executor` (L2) publishes `/<ns>/explore_active` (Bool, latched) and `terrain_hazards` and `return_relay` read only that. `survivor_detector` only announces a sighting on `/<ns>/survivor`; `nav_executor` pauses its goal timer and sends the stop through the arbiter.

**⑤ Large nodes.** The single `Executor` class in `nav_executor` (866 lines) handles seven things: goal intake and checks, Nav2 planning and following, failure handling, stuck escape, fall watch, comm pause, and homing and completion. `husky_mission` (291 lines) has three roles: phase progression, survivor tally, and coordinate merging (world coordinates via `map_anchor`, grouping reports within 3 m). Fix: split `nav_executor` into goal selection, recovery and following, and move its decision parts into ROS-free files with unit tests, like `arbiter_logic.py` · `return_logic.py`, leaving only topic and action wiring in the node; move the tally and merge out of `husky_mission` into a survivor-list node, keeping `husky_mission` as the only writer of `/mission/state`.

### Reproducibility and environment

| Limitation | Impact in the final 10 runs | Verified cause | Response (planned) |
| --- | --- | --- | --- |
| Simulation only | No real-robot results | Equipment limits (Husky A200 is quote-only, A1 discontinued) | Deployment assumptions documented (done); retest gait and odom correction for Go2 |
| Simulation speed (RTF 0.28) | 50-65 min wall time per run (83.7 min for the first run only). 8,474-9,868 MPPI rate misses per run, yet 9/10 passed | Gazebo + Nav2 + 2 SLAM + MPPI load even headless. The first run's RTF 0.186 is unexplained | Measure load per node |
| Version and environment gaps | Docker fresh build and 95 unit tests pass; full mission in a container not checked | setup.py 0.3.0 vs package.xml 0.2.0; no tags, CI, or apt pinning | Align versions, add tags and CI, run one full mission in a container |
| SLAM drift and map quality | No problem on the current map: shared-pose error max 0.22-0.36 m per run (trap-prone terrain removed from the layout, re-aligned per set to Husky) | Why SLAM drifts during in-place walking is unresolved. Offline comparison on the same bag varied 0.97-4.03 m and was dropped. Map quality not measured (maps were not saved) | Add runs that save the map; isolate the cause with online repeats |
