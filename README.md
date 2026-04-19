# AutoSim Agent

AutoSim Agent is a fast, local-first MVP for **Track 4: Physical AI + Simulation**. It demonstrates an agentic loop for emergency-response simulation generation:

1. Generate a structured scenario brief
2. Generate storyboard keyframes
3. Generate a short simulation output
4. Critique the first version
5. Improve the scenario automatically
6. Show Version 1 vs Version 2 side by side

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

## Local Run

```bash
cd autosim_agent
python3 -m pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

Open the local Streamlit URL, and the app will start with a polished default run already loaded.
