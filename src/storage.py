# src/storage.py
import json
from pathlib import Path

TEMPLATES_FILE = Path(__file__).resolve().parent.parent / "templates" / "templates.json"
TEMPLATES_FILE.parent.mkdir(parents=True, exist_ok=True)

def load_templates():
    if not TEMPLATES_FILE.exists():
        return {"signatures": {}, "rhythms": {}}
    with open(TEMPLATES_FILE, "r") as f:
        return json.load(f)

def save_templates(data):
    with open(TEMPLATES_FILE, "w") as f:
        json.dump(data, f, indent=2)
