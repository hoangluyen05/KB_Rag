"""Normalize reviewed extracted text for inspection; does not publish it into the KB."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "sources" / "extracted_documents"
for path in ROOT.glob("*.json"):
    item = json.loads(path.read_text(encoding="utf-8"))
    if item.get("status") != "fetched":
        continue
    item["text"] = re.sub(r"[ \t]+", " ", item.get("text", "")).strip()
    path.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Normalized", path.name)
