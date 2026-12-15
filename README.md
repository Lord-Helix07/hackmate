# hackmate

Team repo for the Cognee and Entire hackathon.

`data/` has two sample files: an incident note and a support ticket. `memory_app.py` loads them into Cognee and asks questions against that memory.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install cognee
cp .env.example .env   # local only; do not commit .env
python memory_app.py load
python memory_app.py ask "What caused the incident and which ticket is related?"
```
