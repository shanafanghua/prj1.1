from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def fail(message:str)->None:
    raise AssertionError(message)


def main()->None:
    news=json.loads((ROOT/"data/news/2026-12-06.json").read_text(encoding="utf-8"))
    translations=json.loads((ROOT/"data/translations/2026-12-06.json").read_text(encoding="utf-8"))
    assert news["date"]=="2026-12-06" and news["timezone"]=="UTC"
    assert {r["id"] for r in news["regions"]}=={"north-america","south-america","europe","africa","middle-east","asia","oceania"}
    assert len(news["items"])>=9
    for item in news["items"]:
        assert item["url"].startswith("https://") and item["source"]
        assert item["status"] in {"confirmed","attributed","preliminary","scheduled","forecast"}
        assert set(translations["items"][item["id"]])==set(translations["languages"])
    html=(ROOT/"index.html").read_text(encoding="utf-8")
    assert "download" not in html.lower()
    assert "http://" not in html and "https://" not in html
    bundle=(ROOT/"assets/data-bundle.js").read_text(encoding="utf-8")
    assert bundle.startswith("window.DAY_NEWS_DATA=")
    png=ROOT/"output/entry.png"
    raw=png.read_bytes(); assert raw[:8]==b"\x89PNG\r\n\x1a\n"
    width,height=struct.unpack(">II",raw[16:24]); assert width<=1024 and height<=1024
    assert len(raw)<=1024*1024
    print(json.dumps({"result":"pass","stories":len(news["items"]),"languages":len(translations["languages"]),"png":{"width":width,"height":height,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}},indent=2))


if __name__=="__main__":
    try: main()
    except Exception as exc:
        print(json.dumps({"result":"fail","error":str(exc)}));sys.exit(1)
