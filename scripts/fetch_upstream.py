"""Fetch pinned official reference copies without adding them to the distribution."""

from __future__ import annotations

import hashlib
import json
import os
import urllib.request
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "data" / "upstream" / "MANIFEST.json"
DESTINATION = Path(os.environ.get("BYTESZ_UPSTREAM", str(MANIFEST.parent)))


def main() -> None:
    sources = json.loads(MANIFEST.read_text(encoding="utf-8"))
    DESTINATION.mkdir(parents=True, exist_ok=True)
    for name, metadata in sources.items():
        request = urllib.request.Request(
            metadata["url"], headers={"User-Agent": "Mozilla/5.0 (compatible; reference-fetch)"}
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read()
        if len(data) != metadata["size"] or hashlib.sha256(data).hexdigest() != metadata["sha256"]:
            raise SystemExit(
                f"{name}: the reference changed; review it before updating the manifest"
            )
        (DESTINATION / name).write_bytes(data)
        print(f"{name}: verified")


if __name__ == "__main__":
    main()
