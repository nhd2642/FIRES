# History & Previous Architecture

## Development history (2026-11-03 to 11-28)

| Stage | Dates | Content |
| --- | --- | --- |
| 1. A1 gait | 11-03 to 04 | investigated CHAMP A1 forward/backward asymmetry in Gazebo Classic, tried an RL gait (rl_sar). Re-tuned the gait and kept CHAMP |
| 2. Comm, return, Nav2, terrain | 11-06 to 07 | rewrote `comm_relay` (return, arbitration, filter, executor). Fixed CHAMP odom. New package `terrain_perception` |
| 3. Nav2 following | 11-08 | goal check window, turn first, planning through unknown cells, result recording system |
| 4. Zones, done, comm, people | 11-09 to 10 | fixed the local costmap lidar layer (`max_obstacle_height`), zone split, done → return, user comm on/off, person detection |
| 5. Move to Gazebo Sim | 11-10 | ported to Fortress, software rendering, sim-time limits, SAHI person detection, rectangular footprint |
| 6. Stalls and traps | 11-10 to 11 | fix9-fix15: excluded DWB stop trajectories, closed paths |
| 7. Experiment rules | 11-11 to 12 | one change, two runs, same-time comparison; fix16-19 |
| 8. Mission v2 | 11-12 to 14 | 3 sets + common building, autonomous Husky, A1 following, Husky-referenced correction → full mission PASS |
| **9. Robustness experiments** | 11-19 to 20 | rule-breaking set 4 added, stall diagnosis tools, local controller DWB → MPPI adopted (reverse, Smac, sideways steps and SLAM parameters rejected or stopped) |
| 10. Interfaces, exploration, detection | 11-26 to 27 | our own action/service/msg, revisit prevention, exploration 0.35 m/s, YOLOv4-tiny person detection, SLAM on slopes (S3), end-of-set wait 10 s (W1) |
| 11. SLAM heading, analysis | 11-28 | SLAM shared-pose heading correction (R1), A1 proximity and duplicate report analysis |
| 12. A1 contact | 11-29 | mark the other A1 in the local costmap (P1) |
| 13. Duplicate reports | 11-30 | Husky merge distance 1.5 → 3.0 m (M1) |

## Previous architecture (as of fix15, 2026-11-11)

Before mission v2 there was **one building and a stationary Husky**. The two A1s explored the south and north zones split at the Husky (y = 0) and returned to their spawns when done.

### What changed

| Before | Now (mission v2) |
| --- | --- |
| one building (`disaster.world`) | 4 sets + common building (`mission.world`, `make_world.py`) |
| stationary Husky | autonomous Husky (`husky_driver`) |
| fixed zone boundary y = 0 (`husky_zone_planner`) | zone rectangles per set (`/mission/state`) |
| `husky_comm_switch`, `husky_survivor_board` | merged into `husky_mission` |
| return to spawn | return to the explore start of each set |
| map merge = spawn poses | + Husky-referenced correction on set arrival |
| — | A1 following (`a1_follower`) |

### Previous performance (for reference)

| Run (sim time) | area at 300 s m² | area at 600 s m² | total stall s | home reached | mannequins /3 |
| --- | --- | --- | --- | --- | --- |
| fix13 (900 s) | 106.5 | 118.5 | 304 | 1/2 | 2 |
| fix12 (900 s) | 88.7 | 110.3 | 104 | 0/2 | 3 |
| fix12 (600 s) | 104.9 | 115.7 | 60 | 1/2 | 2 |
| fix7 (600 s) | 82.6 | 97.8 | 104 | 0/2 | 1 |

Differences in explored area were within run-to-run noise (±20 m²), which led to the "one change, two runs, same-time comparison" experiment rule.
