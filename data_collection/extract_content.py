"""Fetch source pages for review. Failed pages are recorded as failures, never fabricated."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import requests
from bs4 import BeautifulSoup
from sources import load_manifest

OUT = Path(__file__).resolve().parents[1] / "sources" / "extracted_documents"
OUT.mkdir(parents=True, exist_ok=True)
for source in load_manifest():
    if source.get("status") == "local_dataset":
        continue
    result = {"source_id": source["id"], "url": source["url"], "fetched_at": datetime.now(timezone.utc).isoformat()}
    try:
        response = requests.get(source["url"], timeout=25, headers={"User-Agent": "DiabetesKBResearch/1.0 (educational project)"})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]): tag.decompose()
        result.update({"status": "fetched", "http_status": response.status_code, "title": soup.title.get_text(" ", strip=True) if soup.title else source["title"], "text": re.sub(r"\n{3,}", "\n\n", soup.get_text("\n", strip=True))})
    except Exception as exc:
        result.update({"status": "failed", "error": str(exc)})
    (OUT / f"{source['id']}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(source["id"], result["status"])
