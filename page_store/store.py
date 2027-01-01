"""The store: one folder per snapshot, holding index.csv, README.md and the page copies.

A new run always gets a new folder, so a live fetch can never overwrite an earlier capture.
"""
import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path

from .fetcher import Result
from .links import Link, item_id

FIELDS = [
    "link_id", "rival", "item_number", "product", "url", "status", "reason", "page_file",
    "saved_at", "http_status", "attempts", "sha256",
]


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


class Snapshot:
    def __init__(self, folder: Path, title: str, rows: list[dict] | None = None):
        self.folder, self.title = folder, title
        self.rows = rows or []

    @classmethod
    def create(cls, folder: Path, title: str) -> "Snapshot":
        (folder / "pages").mkdir(parents=True, exist_ok=False)
        return cls(folder, title)

    @classmethod
    def open(cls, folder: Path) -> "Snapshot":
        title = (folder / "README.md").read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
        with open(folder / "index.csv", newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for row in rows:  # folders written before this column existed
            row.setdefault("item_number", item_id(row["url"]))
            row.setdefault("product", "")
        return cls(folder, title, rows)

    def failed_links(self) -> list[Link]:
        return [Link(r["link_id"], r["url"], r["rival"], r["product"]) for r in self.rows if r["status"] == "failed"]

    def add(self, link: Link, result: Result, saved_at: str = "") -> None:
        """Record a link. Adding the same link again replaces it, which is how reruns work."""
        for old in [r for r in self.rows if r["link_id"] == link.link_id]:
            if old["page_file"]:
                (self.folder / old["page_file"]).unlink(missing_ok=True)
            self.rows.remove(old)
        page_file = digest = ""
        if result.markdown:
            page_file = f"pages/{link.link_id}-{link.rival or 'unknown'}.md"
            data = result.markdown.encode("utf-8")
            (self.folder / page_file).write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
        self.rows.append({
            "link_id": link.link_id, "rival": link.rival,
            "item_number": item_id(link.url),
            "product": link.product, "url": link.url,
            "status": result.status, "reason": result.reason, "page_file": page_file,
            "saved_at": saved_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "http_status": result.http_status if result.http_status is not None else "",
            "attempts": result.attempts, "sha256": digest,
        })
        self.rows.sort(key=lambda r: r["link_id"])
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
            "| Link ID | Rival | Item number | Product | Link | Status | Saved copy | Reason |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for r in self.rows:
            link = f"<{_cell(r['url'])}>" if r["url"] else "none"
            copy = f"[open]({r['page_file']})" if r["page_file"] else "none"
            status = "saved" if r["status"] == "saved" else "**FAILED**"
            lines.append(f"| {r['link_id']} | {r['rival']} | {r['item_number']} | {_cell(r['product'])} | {link} | {status} | {copy} | {_cell(r['reason'])} |")
        (self.folder / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
