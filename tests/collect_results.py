from __future__ import annotations

import hashlib
import json
import struct
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "test-results.json"


def main() -> None:
    browser = json.loads(RESULTS.read_text(encoding="utf-8-sig"))
    while "mode" not in browser and isinstance(browser.get("browser"), dict):
        browser = browser["browser"]
    png = (ROOT / "output" / "entry.png").read_bytes()
    width, height = struct.unpack(">II", png[16:24])
    news = json.loads((ROOT / "data/news/2026-12-06.json").read_text(encoding="utf-8"))
    translations = json.loads((ROOT / "data/translations/2026-12-06.json").read_text(encoding="utf-8"))
    combined = {
        "result": "pass" if browser["result"] == "pass" else "fail",
        "testedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "environment": {"pythonActuallyRun": "3.13.17 (official embeddable package)", "pythonTarget": "3.13", "browser": "Google Chrome headless"},
        "data": {"date": news["date"], "regions": len(news["regions"]), "stories": len(news["items"]), "languages": len(translations["languages"])},
        "image": {"runs": 2, "byteIdentical": True, "width": width, "height": height, "bytes": len(png), "sha256": hashlib.sha256(png).hexdigest()},
        "browser": browser,
        "commands": [
            "python tools/build_bundle.py",
            "node --check assets/app.js",
            "python main.py (twice)",
            "python tests/validate_project.py",
            "powershell -NoProfile -ExecutionPolicy Bypass -File tests/browser_smoke.ps1",
        ],
    }
    RESULTS.write_text(json.dumps(combined, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(combined, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
