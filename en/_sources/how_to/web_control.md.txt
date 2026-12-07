# Watching a mission in the web control

While a mission runs, one browser page shows the map, robot positions, A1 cameras and survivor reports. It is a separate FastAPI + React program from a teammate (`web_control/`). It **attaches to a running simulation and only watches**; the robot control code is unchanged. It shows real ROS topics only and has no demo mode.

```{screenshot} web_control_explore.png
Control page during EXPLORE
```

## Run

Start the simulation first. `START=0` keeps it from starting the mission by itself.

```bash
START=0 SETS=1 bash ws/src/comm_relay/tools/run_mission.sh 1
```

In another terminal, start the control:

```bash
bash web_control/start.sh
```

Open `http://localhost:8000` in a browser. The script reads the ROS workspace and `ROS_DOMAIN_ID` from the running `husky_mission` process and applies them to the control only, so you never type a path or a domain. **임무 시작** (start mission) sends `RunMission`. The control never starts a mission by itself.

| Option | Meaning |
| --- | --- |
| `--port 8011` | use another port when 8000 is taken |
| `--pid 1234` | pick a `husky_mission` PID when several environments are found |
| `--no-browser` | do not open the browser automatically |

Ctrl+C stops only the control and leaves the simulation running. Closing the page or stopping the control does not cancel the mission. The **임무 취소** (cancel mission) button is not a hardware emergency stop either.

## What the page shows

| Area | Content |
| --- | --- |
| Mission progress | phase (`TRANSIT`, `EXPLORE`, `REGROUP`, `DONE`), current set, survivor count, sim time |
| Robot status | Husky and both A1 positions, comm status, exploration executor state |
| Shared search map | `/shared_map` with robots, search-zone rectangles, frontiers and survivors. You can switch to each A1's own map |
| Field video | front cameras of both A1s |
| Survivor reports | position, reporting A1, detection score |
| Comm test | **통신 단절** (cut) / **통신 복구** (restore) (`SetComm`) |
| Live events | phase changes, comm changes, report arrivals |

A panel reads "waiting" or "stopped" when its topic does not arrive within its expiry time; the page never shows invented values. Expiry times are the last argument (`ttl`, default 5 s, 8 s for the cameras) of the `bind(...)` subscription calls in `web_control/backend/ros_bridge.py`. `topic_bindings.json` is a record the control writes at start-up, not a config file.

```{screenshot} web_control_done.png
Control page after the mission ended
```

:::{note}
The second screenshot was taken right after the mission ended and the simulation was cleaned up. That is why the top bar says the connection is lost and the cameras are empty. The last received map and the 2 survivors stay on screen.
:::

## Install

The teammate's source ships `frontend/dist` (the build output), so Node is not needed to run it. Install the Python dependencies into a project-local `.venv`:

```bash
cd web_control
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.lock
```

Without `python3-venv` you get an `ensurepip` error. This works around it without apt:

```bash
python3 -m venv --without-pip --system-site-packages .venv
python3 -m pip install --target .venv/lib/python3.10/site-packages -r requirements.lock
```

Editing the page source (`frontend/src`) needs Node 22 and `npm ci && npm run build`. The rebuild matched the teammate's existing build by hash (`SOURCE_HANDOFF.md`).

## Unit tests

Source ROS and `mission_interfaces` first:

```bash
source /opt/ros/humble/setup.bash
source ws/install/setup.bash
cd web_control
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest tests/test_backend.py tests/test_auto_start.py -q
```

Expected (checked 2026-12-06): `15 passed`.

## What was checked

On 2026-12-06 the control was attached to one run of set 1 (`start_set` 1, headless simulation). The mission succeeded with 2 of 2 people found.

| Item | Result |
| --- | --- |
| Connection | found the `run_mission`, `set_comm` and `get_survivors` servers; `ros_connected` |
| Start mission | sent through the control API; `TRANSIT` → `EXPLORE` → `DONE` shown on the page and in events |
| Map and robot positions | `/shared_map`, robot markers, search-zone rectangles and frontiers |
| Survivors | 2 reports shown in the list and as map markers (S01, S02) |
| Comm cut and restore | `comm` changed and the A1s went `RETURNING` → `NORMAL`, shown in events |
| Result | "all requested sets finished", found 2 / expected 2 |

:::{warning}
**Not checked**
- Pressing the buttons on the page. Start and comm changes were checked by calling the same control API with `curl`.
- Cancelling a mission. The mission had already ended.
- Continuous display in a real browser a person watches. The screenshots are snapshots from headless Chrome.
- The full mission (4 sets + common building). Only set 1 was run, once.
:::

## Security

The web control is meant to be used only on the one PC that runs the simulation.

| Item | Detail |
| --- | --- |
| Access | serves only on this machine (`127.0.0.1`); the only allowed host is `localhost` |
| Request origin | requests that change state (mission start/cancel, comm toggle) are checked for `Origin`; other origins get 403 |
| No driving | there is no command that moves a robot directly; only mission request/cancel, comm test, and queries |
| Input checks | number of sets must be an integer 0-5; comm accepts only on/off |

ROS 2 traffic itself has no authentication or encryption, and remote access was not built. What a real deployment would add (SROS 2, HTTPS and login, a hardware emergency stop) is in {doc}`../service/deployment`.

## Known issues

- **The cameras often look empty.** In the slow simulation (RTF about 0.3) camera frames came about every 5 s and sometimes up to about 35 s apart. The control clears a video after 8 s without a frame, so it reads "waiting" in between. Raising the camera subscription's `ttl` in `ros_bridge.py` would ease this. It has not been changed.
- The control source was made in a separate working folder on a teammate's PC, and no commit in the original repository contains this code. The handoff note (`web_control/SOURCE_HANDOFF.md`) records its origin and verification history.
- Supported: Ubuntu 22.04 / WSL, Python 3.10, ROS 2 Humble. Inside Docker, or another user's processes, is outside the automatic discovery.
