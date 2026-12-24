import json
from pathlib import Path

MANIFEST = Path(__file__).parent / "source_manifest.json"

def load_manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))
