---
title: Accessible Crisis Communication Hub
emoji: 🚨
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---

# Accessible Crisis Communication Hub

An OpenEnv-style environment for training and evaluating AI agents on inclusive, accessibility-first emergency communication.

## Why This Environment

Real emergency alerts often fail vulnerable groups first. This environment simulates high-stakes crisis response where the agent must:

- choose the right communication channel per population group,
- adapt content for disability and language needs,
- prioritize critical information under time pressure,
- and allocate scarce evacuation resources.

The scenarios are grounded in practical accessibility guidance (ADA emergency planning, WCAG communication principles, and CAP-style multi-channel alerting).

## Environment API

Core endpoints:

- `POST /reset` — start an episode, optionally with `task_id`
- `POST /step` — execute one `CrisisAction`
- `GET /state` — retrieve `CrisisState`
- `GET /tasks` — list available tasks
- `GET /health` — service health check

## Action Space

`CrisisAction` fields:

- `action_type`: one of:
  - `send_alert`
  - `check_acknowledgments`
  - `dispatch_evacuation`
  - `update_alert`
  - `request_situation_update`
- `target_group` (optional): population group id
- `channel` (optional): alert channel
- `content` (optional): message text
- `priority_level`: `critical` | `urgent` | `informational`
- `language`: typically `en`, `es`, `zh`
- `simplification_level`: `standard` | `simplified` | `very_simplified`

## Observation Space

`CrisisObservation` includes:

- emergency context: `emergency_type`, `severity`, `location`, `situation_update`
- populations and needs: `affected_populations`
- channel availability: `available_channels`
- response tracking: `acknowledgments`, `alerts_sent`
- runtime context: `resources_available`, `step_count`, `max_steps`, `time_elapsed_seconds`
- RL fields: `reward`, `done`

## Population Groups

The environment models groups including:

- `general`
- `deaf_hoh`
- `blind_low_vision`
- `cognitive`
- `non_english_es`
- `non_english_zh`
- `mobility_impaired`
- `elderly`

Each group has explicit channel compatibility rules and adaptation requirements.

## Available Tasks

- `task_easy_fire` (easy, max 15 steps): office fire, all channels operational
- `task_medium_earthquake` (medium, max 30): aftershock + channel degradation
- `task_hard_chemical` (hard, max 45): cascading failures + directive shifts
- `task_expert_multisite` (expert, max 60): dual-site coordination under shared resources

## Reward Function (Dense)

Positive signals include:

- correct channel-to-group mapping,
- adapted content (simplified text or translation),
- timely dispatch,
- acknowledgment progress,
- and evacuation dispatch for mobility-vulnerable groups.

Negative signals include:

- inaccessible channel choices,
- missing critical content,
- non-adapted messaging,
- duplicate/wasteful actions,
- delayed critical alerts.

## Grading (0.0-1.0)

Final episode score is a weighted blend:

- coverage: 40%
- adaptation: 25%
- timeliness: 20%
- efficiency: 15%

## Local Setup

### 1) Install dependencies

```bash
pip install -r server/requirements.txt
pip install -r requirements.txt
```

### 2) Run the environment server

```bash
uvicorn server.app:app --host 0.0.0.0 --port 7860
```

### 3) Quick endpoint checks

```bash
curl http://localhost:7860/health
curl http://localhost:7860/tasks
curl -X POST http://localhost:7860/reset -H "Content-Type: application/json" -d '{"task_id":"task_easy_fire"}'
```

## Baseline Inference

`inference.py` uses the OpenAI-compatible client and logs structured run events:

- `[START]`
- `[STEP]`
- `[END]`

### Required environment variables

```bash
export ENV_URL="http://localhost:7860"
export API_BASE_URL="https://api.openai.com/v1"
export MODEL_NAME="gpt-4o"
export OPENAI_API_KEY="your-key"  # or HF_TOKEN
```

### Run

```bash
python inference.py
```

Outputs:

- stdout structured logs for evaluation
- `inference_results.json` with per-task and average scores

## Docker

Build and run:

```bash
docker build -t accessible-crisis-comms -f server/Dockerfile .
docker run --rm -p 7860:7860 accessible-crisis-comms
```

## Project Layout

```text
.
├── inference.py
├── openenv.yaml
├── pyproject.toml
├── requirements.txt
├── README.md
└── server/
    ├── app.py
    ├── environment.py
    ├── models.py
    ├── tasks.py
    ├── scenarios.py
    ├── populations.py
    ├── channels.py
    ├── rewards.py
    ├── graders.py
    ├── requirements.txt
    └── Dockerfile
```
