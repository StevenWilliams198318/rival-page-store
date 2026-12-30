"""The store: one folder per snapshot, holding index.csv, README.md and the page copies.

A new run always gets a new folder, so a live fetch can never overwrite an earlier capture.
"""
import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path

from .fetcher import Result
from .links import Link

FIELDS = [
    "row", "rival", "url", "status", "reason", "page_file",
    "saved_at", "http_status", "attempts", "sha256",
]


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


class Snapshot:
    def __init__(self, folder: Path, title: str):
        self.folder, self.title = folder, title
        (folder / "pages").mkdir(parents=True, exist_ok=False)
        self.rows: list[dict] = []

    def add(self, link: Link, result: Result) -> None:
        page_file = digest = ""
        if result.markdown:
            page_file = f"pages/{link.row:02d}-{link.rival or 'unknown'}.md"
            data = result.markdown.encode("utf-8")
            (self.folder / page_file).write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
        self.rows.append({
            "row": link.row, "rival": link.rival, "url": link.url,
            "status": result.status, "reason": result.reason, "page_file": page_file,
            "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "http_status": result.http_status if result.http_status is not None else "",
            "attempts": result.attempts, "sha256": digest,
        })
        self._write()  # after every page, so an interrupted run keeps what it has

    def _write(self) -> None:
        with open(self.folder / "index.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, FIELDS)
            writer.writeheader()
            writer.writerows(self.rows)
        saved = sum(r["status"] == "saved" for r in self.rows)
        lines = [
            f"# {self.title}", "",
            f"{len(self.rows)} links: {saved} saved, {len(self.rows) - saved} failed.", "",
            "| Row | Rival | Link | Status | Saved copy | Reason |",
            "|---|---|---|---|---|---|",
        ]
        for r in self.rows:
            link = f"<{_cell(r['url'])}>" if r["url"] else "none"
            copy = f"[open]({r['page_file']})" if r["page_file"] else "none"
            status = "saved" if r["status"] == "saved" else "**FAILED**"
            lines.append(f"| {r['row']} | {r['rival']} | {link} | {status} | {copy} | {_cell(r['reason'])} |")
        (self.folder / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
