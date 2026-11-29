"""Raw text storage in the data repository.

raw/<source>/<source_id>.txt   posting text, exactly as hashed
raw/<source>/index.json        what the collector knows about each posting
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from ..core.models import Posting, PostingRef, SaveStatus

JST = ZoneInfo("Asia/Tokyo")


class FileRawStore:
    def __init__(self, data_dir: Path, clock=lambda: datetime.now(timezone.utc)):
        self._raw_dir = data_dir / "raw"
        self._clock = clock
        self._indexes: dict[str, dict[str, dict]] = {}

    def save(self, source: str, ref: PostingRef, company: str, posting: Posting) -> SaveStatus:
        now = self._clock()
        today = now.astimezone(JST).date().isoformat()
        digest = hashlib.sha256(posting.text.encode("utf-8")).hexdigest()

        index = self._index(source)
        previous = index.get(ref.source_id)
        if previous is None:
            status = "new"
        elif previous["raw_sha256"] != digest:
            status = "changed"
        else:
            status = "unchanged"

        if status != "unchanged":
            directory = self._raw_dir / source
            directory.mkdir(parents=True, exist_ok=True)
            (directory / f"{ref.source_id}.txt").write_text(posting.text, encoding="utf-8")

        index[ref.source_id] = {
            "company": company,
            "url": ref.url,
            "title": posting.title,
            "posted_at": posting.posted_at,
            "first_seen_at": previous["first_seen_at"] if previous else today,
            "last_seen_at": today,
            "fetched_at": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "raw_sha256": digest,
        }
        return status

    def flush(self) -> None:
        for source, index in self._indexes.items():
            if not index:
                continue
            directory = self._raw_dir / source
            directory.mkdir(parents=True, exist_ok=True)
            (directory / "index.json").write_text(
                json.dumps(dict(sorted(index.items())), ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

    def _index(self, source: str) -> dict[str, dict]:
        if source not in self._indexes:
            path = self._raw_dir / source / "index.json"
            self._indexes[source] = (
                json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            )
        return self._indexes[source]
