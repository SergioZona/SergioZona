#!/usr/bin/env python3
"""Sync active Credly certification badges into README.md."""

from datetime import date
import json
from pathlib import Path
import re
import urllib.request

CREDLY_USER = "sergio-julian-zona-moreno"
BADGES_URL = f"https://www.credly.com/users/{CREDLY_USER}/badges.json"
README_PATH = Path("README.md")
START_MARKER = "<!-- CREDLY:START -->"
END_MARKER = "<!-- CREDLY:END -->"


def fetch_badges() -> list[dict]:
    req = urllib.request.Request(
        BADGES_URL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; GitHubProfileSync/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload.get("data", [])


def is_active_certification(badge: dict, today_iso: str) -> bool:
    if badge.get("state") != "accepted":
        return False

    expires = badge.get("expires_at_date") or ""
    if expires and expires < today_iso:
        return False

    template = badge.get("badge_template") or {}
    name = template.get("name") or ""
    category = template.get("type_category") or ""
    return category == "Certification" or "Certified" in name


def render_badges(badges: list[dict]) -> str:
    if not badges:
        return '<p align="center"><em>No active certifications found.</em></p>'

    items = []
    for badge in badges:
        badge_id = badge.get("id", "")
        img_url = badge.get("image_url", "")
        name = (badge.get("badge_template") or {}).get("name", "Certification")
        href = f"https://www.credly.com/badges/{badge_id}"
        items.append(
            f'<a href="{href}" title="{name}"><img src="{img_url}" alt="{name}" width="110" /></a>'
        )
    return '<p align="center">\n  ' + "&nbsp;&nbsp;\n  ".join(items) + "\n</p>"


def main() -> None:
    today_iso = date.today().isoformat()
    badges = [b for b in fetch_badges() if is_active_certification(b, today_iso)]
    block = f"{START_MARKER}\n{render_badges(badges)}\n{END_MARKER}"

    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise SystemExit(f"Markers {START_MARKER} / {END_MARKER} not found in {README_PATH}")

    updated = pattern.sub(block, content, count=1)
    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")
        print(f"Updated {README_PATH} with {len(badges)} active certification(s).")
    else:
        print(f"No changes ({len(badges)} active certification(s)).")


if __name__ == "__main__":
    main()
