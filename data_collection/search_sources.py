"""Print the project's fixed, verified source list; no dataset search or CSV use."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sources import load_manifest

if __name__ == "__main__":
    for source in load_manifest():
        print(f"{source['id']} | {source['organization']} | {source['title']}\n  {source['url']}")
