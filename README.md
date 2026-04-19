# AutoSim Agent

AutoSim Agent is a fast, local-first MVP for **Track 4: Physical AI + Simulation**. It demonstrates an agentic loop for emergency-response simulation generation:

1. Generate a structured scenario brief
2. Generate storyboard keyframes
3. Generate a short simulation output
4. Critique the first version
5. Improve the scenario automatically
6. Show Version 1 vs Version 2 side by side

The app is optimized for a 2-minute hackathon demo. It is intentionally built to **fully work locally today** with polished mock assets, while keeping BytePlus Seed integrations isolated behind provider layers for later upgrade.

## Track Alignment

This project is aligned with the track in product direction and system design:

- `Seed 2.0` is the intended scenario planning / critique / improvement layer
- `Seedream 5.0` is the intended storyboard and keyframe layer
- `Seedance 2.0` is the intended async video generation layer
- the app is centered on synthetic training environments for emergency response and physical-world decision making

Important submission note:

- local mock mode is excellent for iteration and demo reliability
- but the final recorded submission should be run with live BytePlus video generation enabled
- for strict compliance with the rule that video generation must run on BytePlus Seed models, do not record the final demo with mock video tasks

## Why This Is Agentic

This MVP is not a one-shot content generator. It has a visible multi-step loop:

- `Scenario Planner Agent` turns user intent into a structured simulation spec.
- `Storyboard Generator` converts the spec into keyframes with camera, lighting, and motion cues.
- `Video Generator` creates a BytePlus-shaped async task and produces a demo-ready simulation artifact.
- `Critic Agent` scores realism, difficulty, training value, hazard diversity, and edge-case usefulness.
- `Improvement Agent` modifies the simulation based on the critique and regenerates a stronger Version 2.

That loop is the core product story: the system notices what is missing and improves the simulation autonomously.

## Project Structure

```text
autosim_agent/
  app.py
  workflow.py
  requirements.txt
  README.md
  .env.example
  services/
    llm_provider.py
    image_provider.py
    video_provider.py
    mock_provider.py
  agents/
    planner.py
    storyboard.py
    critic.py
    improver.py
  utils/
    schemas.py
    scoring.py
    render.py
  outputs/
  assets/
```

## BytePlus References Used

The implementation and model choices are based on the official BytePlus ModelArk docs:

- [Model list](https://docs.byteplus.com/en/docs/ModelArk/1330310)
- [Seedance 2.0 tutorials](https://docs.byteplus.com/en/docs/ModelArk/2291680)
- [Video generation tutorials](https://docs.byteplus.com/en/docs/ModelArk/2298881)
- [Seedance 2.0 prompt guide](https://docs.byteplus.com/en/docs/ModelArk/2222480)
- [API - Create task](https://docs.byteplus.com/en/docs/ModelArk/1520757)
- [API - Query task status](https://docs.byteplus.com/en/docs/ModelArk/1521309)
- [API - Query task list](https://docs.byteplus.com/en/docs/ModelArk/1521675)
- [Quick start](https://docs.byteplus.com/en/docs/ModelArk/1399008)

Key implementation notes from those docs:

- Base URL defaults to `https://ark.ap-southeast.bytepluses.com/api/v3`
- Text model default: `seed-2-0-lite-260228`
- Image model default: `seedream-5-0-260128`
- Video model default: `dreamina-seedance-2-0-fast-260128`
- Video generation is async and follows a `create task -> poll status -> retrieve result` workflow

## Local Run

```bash
cd autosim_agent
python3 -m pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

Open the local Streamlit URL, and the app will start with a polished default run already loaded.

## Final Submission Mode

Use this for the actual hackathon recording:

```bash
cd autosim_agent
cp .env.example .env
# add your real BYTEPLUS_API_KEY
# set AUTOSIM_ENABLE_LIVE=1
streamlit run app.py
```

Before recording, confirm in the UI:

- `Submission Readiness` says the run is using live BytePlus video tasks
- Version 1 and Version 2 both show live provider mode for video
- the architecture section maps clearly to Seed 2.0, Seedream 5.0, and Seedance 2.0

## Environment Setup

The app prefers `BYTEPLUS_API_KEY`, even though the official docs often show `ARK_API_KEY`.

```env
BYTEPLUS_API_KEY=your_key_here
BYTEPLUS_BASE_URL=https://ark.ap-southeast.bytepluses.com/api/v3
BYTEPLUS_TEXT_MODEL=seed-2-0-lite-260228
BYTEPLUS_IMAGE_MODEL=seedream-5-0-260128
BYTEPLUS_VIDEO_MODEL=dreamina-seedance-2-0-fast-260128
AUTOSIM_ENABLE_LIVE=0
```

For the hackathon demo, keep `AUTOSIM_ENABLE_LIVE=0`. The app will still show a realistic agent loop, save artifacts, and feel polished without depending on live API availability.

## Where To Plug In Real BytePlus APIs

### `services/llm_provider.py`

- `plan_scenario(...)`
- `critique_scenario(...)`
- `improve_scenario(...)`

These currently default to the mock pipeline for reliability. They already support an optional OpenAI-compatible BytePlus client path for Seed 2.0-style text generation.

### `services/image_provider.py`

- `render_storyboard(...)`

This currently renders polished local storyboard frames with PIL for guaranteed demo quality. A live Seedream path is included, with a TODO around production-grade download handling.

### `services/video_provider.py`

This is the main BytePlus async wrapper required for the submission:

- `create_video_task(prompt, ...)`
- `check_task_status(task_id)`
- `get_video_result(task_id)`

The service:

- mimics the official async task lifecycle
- keeps mock responses BytePlus-shaped
- saves demo artifacts under `outputs/`
- falls back to a local GIF-based simulation video if live calls are unavailable

There are explicit TODO comments where the mock should be replaced or tightened against the final BytePlus REST schema for production use.

## Demo Script For A 2-Minute Presentation

### 0:00-1:00 Live Demo

1. Start on the simulation comparison immediately.
2. Say:
   "AutoSim Agent generates an emergency-response simulation, critiques it, and automatically produces a harder Version 2."
3. Keep the default warehouse scenario or run it live.
4. Point at the top-down simulation:
   "You can see agents moving, smoke reducing visibility, a route getting blocked, and the system rerouting evacuees in real time."

### 1:00-1:30 Technical Architecture

1. Move to the architecture section.
2. Say:
   "Seed 2.0 plans and critiques the scenario, Seedream 5.0 generates the storyboard/keyframes, and Seedance 2.0 runs the async video generation task flow."
3. Mention the agent loop:
   "Generate -> critique -> improve is the core system behavior."

### 1:30-2:00 Vision

1. End on future vision.
2. Say:
   "This can scale from emergency drills to robotics training, warehouse autonomy, and embodied AI benchmarking with automatically generated harder edge cases."

## Why This MVP Is Demo-Ready

- Fully runnable locally
- Fast enough for a live demo
- Clear agentic loop
- Polished mock outputs
- Real BytePlus integration points isolated behind service layers
- Side-by-side V1 vs V2 story that judges can understand immediately
