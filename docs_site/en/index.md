# Disaster Exploration Sim Docs

This is the unified documentation for the disaster exploration simulation: tutorials, concepts, how-to guides, reference, service design and test results.

Three robots work as **one team** in a disaster site built on [Gazebo Sim](https://gazebosim.org/).

- **Husky (Clearpath A200)** is a wheeled robot. It drives itself to a parking spot in front of each building set, runs the mission phases, and collects the people the A1s find.
- **Two A1s (`a1_1`, `a1_2`)** are quadrupeds walking with the [CHAMP](https://github.com/chvmp/champ) gait controller. While moving they follow their own slot behind the Husky; on arrival they enter the south (`a1_1`) and north (`a1_2`) buildings and map them with frontier exploration.
- When a camera spots a person (a mannequin), the A1 stops for 1 s and sends the position to the Husky. If the link to the Husky drops, it retraces the path it came along.

A full mission (4 sets + a common building, 11 people) takes about 880-1,130 s of sim time, roughly 50 minutes of real time. In 10 repeat runs of the final setup, **9 succeeded, 109 of 110 people were found within 1 m, with 0 falls** ({doc}`results/test_results`).

![Mission layout](../images/mission_layout.png)

## How to use this site

- {doc}`tutorials/index` walk you from installation to your first mission and its results.
- {doc}`concepts/index` explain why it is designed this way and how it works inside.
- {doc}`how_to/index` answer "how do I do X?".
- {doc}`reference/index` lists packages, nodes, topics, interfaces and file formats.
- {doc}`service/deployment` describes the proposed survivor search service and a real deployment.
- {doc}`results/index` has repeat-run numbers, known limits and the development history.
- {doc}`contributing/docs_guide` shows how to edit and build this site.

## Table of contents

```{toctree}
:maxdepth: 2
:includehidden:
:titlesonly:

tutorials/index
concepts/index
how_to/index
reference/index
Service design <service/deployment>
results/index
contributing/docs_guide
```

## New here? Read in this order

1. {doc}`getting_started/overview` — a 5-minute picture of what moves and how
2. {doc}`service/deployment` → {doc}`reference/interfaces` — what the service is and how to request it
3. {doc}`getting_started/installation` → {doc}`getting_started/quickstart` — install and run one mission
4. {doc}`tutorials/reading_results` — how to read a result folder
5. {doc}`concepts/architecture` — how the nodes and topics connect
