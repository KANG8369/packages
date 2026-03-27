# ROS2 Package Generation Pipeline

This project restructures the ROS2 package generation pipeline into:

- `agents/`: LLM-facing logic only
- `services/`: deterministic workspace/build/log parsing/context loading utilities
- `orchestrators/`: pipeline control and retry policy
- `domain/`: shared schemas/artifacts
- `app/`: CLI entrypoint

## Current flow

```text
description/<case_name>/task.txt
description/<case_name>/packages/   (optional)
  -> deterministic case loader
  -> Coder Agent (generate)
  -> materialize ROS2 workspace
  -> colcon build
  -> if build fails:
       parse deterministic failure evidence
       -> Coder Agent (repair)
       -> rebuild
  -> stop after max 4 attempts
```

## Case structure

Each case must live in its own directory under `description/`:

```text
description/
  my_case/
    task.txt
    packages/
      some_existing_ros_package/
      another_related_package/
```

- `task.txt` is required.
- `packages/` is optional.
- If `packages/` exists, the pipeline snapshots curated files from those packages and passes that context to the Coder.

## Run

```bash
python3 -m app.main --report reports/run.json
```

## Requirements

- ROS2 installed locally (default: Humble)
- `/opt/ros/<distro>/setup.bash` available
- `/usr/bin/colcon` available
- `OPENAI_API_KEY` set
- Python dependencies installed
