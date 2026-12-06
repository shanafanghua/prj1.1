"""Build a file:// friendly JavaScript data bundle from the editable JSON sources."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_json(path: Path) -> object:
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def main() -> None:
    dates = read_json(ROOT / "data" / "dates.json")
    default_date = dates["default"]
    payload = {
        "dates": dates,
        "news": read_json(ROOT / "data" / "news" / f"{default_date}.json"),
        "translations": read_json(ROOT / "data" / "translations" / f"{default_date}.json"),
        "map": read_json(ROOT / "data" / "map" / "ne_110m_admin_0_countries.geojson"),
        "mapSource": read_json(ROOT / "data" / "map" / "source.json"),
    }
    text = "window.DAY_NEWS_DATA=" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (ROOT / "assets" / "data-bundle.js").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
