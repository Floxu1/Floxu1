"""Fill the poster slices with today's stars, downloads and versions from GitHub's public API."""

import json
import os
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen


USER = "Floxu1"
API = "https://api.github.com"
POSTER = Path(__file__).resolve().parents[1] / "assets" / "poster"
FEATURED = {
    "android": "UAC-SNI-Spoofer-Android",
    "windows": "UAC-SNI-Spoofer-Windows",
    "server": "UAC-Server-Desktop",
    "gateway": "UAC-GATEWAY",
    "tv": "BehroozuacV2ray-Android-TV",
}
SLOT = re.compile(r"\{\{([^|}]+)\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|([^}]+)\}\}")


def fetch(path):
    headers = {"User-Agent": "Floxu1-profile-assets", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(f"{API}/{path}", headers=headers), timeout=30) as response:
        return json.load(response)


def every_page(path):
    items, page = [], 1
    while True:
        batch = fetch(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
        items.extend(batch)
        if len(batch) < 100:
            return items
        page += 1


def collect():
    repos = {repo["name"]: repo for repo in every_page(f"users/{USER}/repos?type=owner")}
    values = {"stars": f"{sum(repo['stargazers_count'] for repo in repos.values()):,}"}
    downloads = published = 0
    for slug, name in FEATURED.items():
        releases = [release for release in every_page(f"repos/{USER}/{name}/releases") if not release["draft"]]
        count = sum(asset["download_count"] for release in releases for asset in release["assets"])
        stable = next((release for release in releases if not release["prerelease"]), None)
        values[f"stars:{slug}"] = f"{repos[name]['stargazers_count']:,}"
        values[f"downloads:{slug}"] = f"{count:,}"
        values[f"version:{slug}"] = re.sub(r"[^\d.]", "", stable["tag_name"]).strip(".") if stable else ""
        downloads += count
        published += len(releases)
    values["downloads"] = f"{downloads:,}"
    values["releases"] = f"{published:,}"
    return values


def number(digits, value, x, y, style, size, fill, anchor):
    """Draw a number with outlines, so it looks the same on every device."""
    scale, pen, shapes = float(size) / 1000, 0, []
    for character in value:
        advance, outline = digits[style][character]
        shapes.append(f'<path transform="translate({pen})" d="{outline}"/>')
        pen += advance
    left = float(x) - (pen * scale if anchor == "end" else 0)
    return (f'<g fill="{fill}" transform="translate({left:.1f} {y}) scale({scale:.4f} -{scale:.4f})">'
            f"{''.join(shapes)}</g>")


def render(output):
    digits = json.loads((POSTER / "digits.json").read_text(encoding="utf-8"))
    values = collect()
    output.mkdir(exist_ok=True, parents=True)
    slices = sorted(POSTER.glob("*.svg"))
    for template in slices:
        filled = SLOT.sub(lambda slot: number(digits, values[slot[1]], *slot.groups()[1:]),
                          template.read_text(encoding="utf-8"))
        (output / template.name).write_text(filled, encoding="utf-8")
    print(f"Rendered {len(slices)} slices: {values}")


if __name__ == "__main__":
    render(Path(sys.argv[1]))
