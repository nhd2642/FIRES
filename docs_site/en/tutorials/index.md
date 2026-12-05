# Tutorials

Tutorials are **learn-by-doing** pages, start to finish. Go through them in order and you will have run a mission, controlled it, interpreted the results and changed the world.

- {doc}`../getting_started/overview`: what moves and how.
- {doc}`../getting_started/installation`: from a fresh Ubuntu 22.04 to a build.
- {doc}`../getting_started/quickstart`: run your first mission.
- {doc}`Run and watch a full mission <first_mission>`: Run the mission with `run_mission.sh` and learn what to look for in each phase.
- {doc}`Start it by hand with the GUI <gui_manual_start>`: Open Gazebo and RViz and type `start`, `0`, `1` into the `husky_mission` terminal.
- {doc}`Comm loss and return <comm_loss>`: Cut the link during exploration and watch the A1s retrace their path.
- {doc}`Run a single set <partial_sets>`: Use `start_set` and `SETS` to test only the set you care about.
- {doc}`Read a result folder <reading_results>`: Read the summary, timeline, events and node logs, and plot them.
- {doc}`Change the world layout <editing_world>`: Change building interiors with `make_world.py` and regenerate `mission.yaml`.

:::{tip}
Every tutorial assumes {doc}`../getting_started/installation` is done and you are in a terminal that ran `source ~/ros2_hw/ws/install/setup.bash`.
:::

```{toctree}
:hidden:
:maxdepth: 1

../getting_started/overview
../getting_started/installation
../getting_started/quickstart
first_mission
gui_manual_start
comm_loss
partial_sets
reading_results
editing_world
```
