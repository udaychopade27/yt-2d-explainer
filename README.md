# Survival Logic — 2D explainer skill

The existing skill lives in `.agents/skills/yt-2d-explainer`. Python 3.12 and FFmpeg/ffprobe are required for production.

```sh
python -m venv .venv
# Activate the environment for your operating system
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m unittest discover -s tests -v
```

Set model and audio asset locations in your environment (see .env.example); do not commit generated projects or credentials. The tests use synthetic inputs, not channel uploads. V1 usage is documented in SKILL.md. V2 is opt-in and does not upload videos.

See [Growth V2 workflow and limitations](docs/GROWTH_V2.md) for the opt-in workflow.

For new cinematic candidates, invoke the repository skill [yt-2d-explainer-v236](.agents/skills/yt-2d-explainer-v236/SKILL.md) and read [V2.3.6 narrative and QA workflow](docs/CINEMATIC_V2_3_6.md). Prior version entrypoints are unchanged; final rendering requires independent review.
