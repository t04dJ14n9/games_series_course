#!/usr/bin/env python3
"""Archive the official GAMES course family into the local Karpathy wiki raw layer.

The script intentionally downloads documents and exercise/code archives, but not
video streams.  Video and external resource links remain in each raw manifest.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from urllib.parse import unquote, urldefrag, urljoin, urlparse

import requests


COLLECTED = "2026-07-13"
USER_AGENT = "Mozilla/5.0 (Macintosh; GAMES course personal archiver/1.0)"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": USER_AGENT})
MAX_TOTAL_BYTES = 15 * 1024**3
MIN_FREE_BYTES = 40 * 1024**3
MAX_SINGLE_BYTES = 2 * 1024**3
FILE_RE = re.compile(
    r"\.(?:pdf|pptx?|zip|rar|7z|tar\.gz|tgz|docx?|ipynb|py|cpp|c|h|hpp|cu|m)"
    r"(?:$|[?#])",
    re.I,
)
RESOURCE_TEXT_RE = re.compile(
    r"(?:作业|课件|讲义|资料|代码|下载|视频|录像|assignment|homework|slide|"
    r"material|resource|download|video|code)",
    re.I,
)
VIDEO_HOSTS = {
    "bilibili.com",
    "www.bilibili.com",
    "youtube.com",
    "www.youtube.com",
    "youtu.be",
    "v.qq.com",
}
RESOURCE_HOST_SUFFIXES = (
    "github.com",
    "gitee.com",
    "pan.baidu.com",
    "feishu.cn",
    "smartchair.org",
    "ces-alpha.org",
)

REPOSITORIES = {
    "003": ["https://github.com/pengsida/learning_research.git"],
    "102": ["https://github.com/Ubpa/GAMES102.git"],
    "103": ["https://github.com/games-webinar/GAMES103.git"],
    "105": ["https://github.com/GAMES-105/games-105.github.io.git"],
    "201": ["https://github.com/taichi-dev/games201.git"],
    "401": ["https://github.com/peridyno/peridyno.git"],
}

COURSES = {
    "001": {
        "title": "图形学中的数学",
        "pages": [
            "https://games-cn.org/games001/",
            "https://games-cn.org/games001-slides/",
        ],
    },
    "002": {
        "title": "图形学研发基础工具",
        "pages": [
            "https://games-cn.org/games002/",
            "https://games-cn.org/games002-slides/",
        ],
    },
    "003": {
        "title": "图形视觉科研基本素养",
        "pages": [
            "https://pengsida.net/games003/",
            "https://games-cn.org/games003-slides/",
        ],
    },
    "101": {
        "title": "现代计算机图形学入门",
        "pages": [
            "https://games-cn.org/intro-graphics/",
            "https://sites.cs.ucsb.edu/~lingqi/teaching/games101.html",
            "https://games-cn.org/graphics-intro-ppt-video/",
        ],
    },
    "102": {
        "title": "几何建模与处理",
        "pages": [
            "https://games-cn.org/games102/",
            "http://staff.ustc.edu.cn/~lgliu/Courses/GAMES102_2020/default.html",
            "https://games-cn.org/games102-slides-and-video/",
        ],
    },
    "103": {
        "title": "基于物理的计算机动画入门",
        "pages": [
            "https://games-cn.org/games103/",
            "https://games-cn.org/games103-slides/",
            "https://games103.games-cn.org/",
        ],
    },
    "104": {
        "title": "现代游戏引擎：从入门到实践",
        "pages": [
            "https://games-cn.org/games104/",
            "https://games104.boomingtech.com/",
            "https://games-cn.org/games104-slides/",
        ],
    },
    "105": {
        "title": "计算机角色动画基础",
        "pages": [
            "https://games-cn.org/games105/",
            "https://games-cn.org/games105-slides/",
            "https://games-105.github.io/",
        ],
    },
    "106": {
        "title": "现代图形绘制流水线原理与实践",
        "pages": [
            "https://games-cn.org/games106/",
            "https://zju-rendering.github.io/games106/",
            "https://games-cn.org/games106-slides/",
        ],
    },
    "201": {
        "title": "高级物理引擎实战指南 2020",
        "pages": [
            "https://games-cn.org/games201/",
            "https://games-cn.org/games201-ppt-video/",
            "https://yuanming.taichi.graphics/teaching/2020-games201/",
        ],
    },
    "202": {
        "title": "高质量实时渲染",
        "pages": [
            "https://games-cn.org/games202/",
            "https://sites.cs.ucsb.edu/~lingqi/teaching/games202.html",
            "https://games-cn.org/games202-slidesandvideo/",
        ],
    },
    "203": {
        "title": "三维重建和理解",
        "pages": [
            "https://games-cn.org/games203sanweishijuehelijie/",
            "https://www.cs.utexas.edu/~huangqx/Games_3D_Recons_Understanding.html",
            "https://games-cn.org/games203-slides/",
        ],
    },
    "204": {
        "title": "计算成像",
        "pages": [
            "https://games-cn.org/games204/",
            "https://www.pointspread.cn/games204",
        ],
    },
    "301": {
        "title": "曲面参数化",
        "pages": [
            "https://games-cn.org/games301/",
            "http://staff.ustc.edu.cn/~renjiec/GAMES301/",
            "http://staff.ustc.edu.cn/~renjiec/GAMES301/program.html",
            "http://staff.ustc.edu.cn/~renjiec/GAMES301/assignment.html",
        ],
    },
    "302": {
        "title": "等几何分析",
        "pages": [
            "https://games-cn.org/games302/",
            "https://games-cn.org/games302-slides/",
        ],
    },
    "401": {
        "title": "泛动引擎（PeriDyno）物理仿真编程与实践",
        "pages": [
            "https://games-cn.org/games401/",
            "https://games-cn.org/games401-slides/",
        ],
    },
}


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.current: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.current = [href, ""]

    def handle_data(self, data: str) -> None:
        if self.current:
            self.current[1] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.current:
            self.links.append((self.current[0], clean_space(self.current[1])))
            self.current = None


def clean_space(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def fetch_page(course: str, source_url: str) -> dict:
    try:
        response = SESSION.get(
            source_url,
            timeout=(5, 20),
            allow_redirects=True,
        )
        response.raise_for_status()
        response.encoding = response.apparent_encoding or response.encoding
        parser = LinkParser()
        # Parsing only the content container avoids treating the global GAMES
        # navigation (links to every other course) as this course's material.
        parser.feed(content_html(response.text))
        links = []
        for href, text in parser.links:
            absolute = urldefrag(urljoin(response.url, href))[0]
            if absolute.startswith(("http://", "https://")):
                links.append({"url": absolute, "text": text})
        return {
            "course": course,
            "source_url": source_url,
            "final_url": response.url,
            "html": response.text,
            "links": links,
            "error": None,
        }
    except Exception as exc:  # Network errors belong in the provenance report.
        return {
            "course": course,
            "source_url": source_url,
            "final_url": source_url,
            "html": "",
            "links": [],
            "error": f"{type(exc).__name__}: {exc}",
        }


def content_html(document: str) -> str:
    """Keep the primary page container and strip executable/navigation chrome."""
    for tag in ("article", "main", "body"):
        match = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", document, re.I | re.S)
        if match:
            document = match.group(1)
            break
    for tag in ("script", "style", "nav", "header", "footer", "aside", "form", "svg"):
        document = re.sub(
            rf"<{tag}\b[^>]*>.*?</{tag}>", "", document, flags=re.I | re.S
        )
    return document


def html_to_markdown(document: str) -> str:
    if not document:
        return ""
    try:
        result = subprocess.run(
            ["pandoc", "-f", "html", "-t", "gfm", "--wrap=none"],
            input=content_html(document),
            text=True,
            capture_output=True,
            check=True,
            timeout=45,
        )
        markdown = result.stdout
    except (FileNotFoundError, subprocess.SubprocessError):
        markdown = re.sub(r"<[^>]+>", " ", content_html(document))
        markdown = clean_space(markdown)
    markdown = re.sub(r"\n{4,}", "\n\n\n", markdown).strip()
    return markdown[:300_000]


def classify_link(link: dict) -> str | None:
    url = link["url"]
    host = urlparse(url).netloc.lower()
    if FILE_RE.search(url):
        return "asset"
    if host in VIDEO_HOSTS or any(host.endswith("." + h) for h in VIDEO_HOSTS):
        return "video"
    if host.endswith(RESOURCE_HOST_SUFFIXES) or RESOURCE_TEXT_RE.search(link["text"]):
        return "resource"
    return None


def inspect_asset(course_url: tuple[str, str]) -> dict:
    course, url = course_url
    error = None
    size = 0
    final_url = url
    content_type = ""
    try:
        response = requests.head(
            url,
            timeout=(10, 25),
            allow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        )
        final_url = response.url
        content_type = response.headers.get("content-type", "")
        size = int(response.headers.get("content-length") or 0)
        if response.status_code >= 400 or not size:
            response = requests.get(
                url,
                timeout=(10, 25),
                allow_redirects=True,
                stream=True,
                headers={"User-Agent": USER_AGENT, "Range": "bytes=0-0"},
            )
            final_url = response.url
            content_type = response.headers.get("content-type", "")
            content_range = response.headers.get("content-range", "")
            range_total = content_range.rsplit("/", 1)[-1]
            if range_total.isdigit():
                size = int(range_total)
            else:
                size = int(response.headers.get("content-length") or 0)
            response.close()
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    return {
        "course": course,
        "url": url,
        "final_url": final_url,
        "bytes": size,
        "content_type": content_type,
        "error": error,
    }


def safe_asset_name(url: str, used: dict[str, str]) -> str:
    basename = unquote(Path(urlparse(url).path).name) or "download"
    basename = unicodedata.normalize("NFKC", basename)
    basename = re.sub(r"[^\w.()+-]+", "-", basename, flags=re.UNICODE).strip("-.")
    if not basename:
        basename = "download"
    if basename in used and used[basename] != url:
        stem, suffix = os.path.splitext(basename)
        basename = f"{stem}-{hashlib.sha256(url.encode()).hexdigest()[:8]}{suffix}"
    used[basename] = url
    return basename


def human_size(size: int) -> str:
    if not size:
        return "size unknown"
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024 or unit == "GiB":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GiB"


def download_asset(asset: dict, destination: Path) -> dict:
    asset = dict(asset)
    if asset["bytes"] > MAX_SINGLE_BYTES:
        asset["download"] = "skipped: exceeds 2 GiB per-file safety limit"
        return asset
    destination.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(destination.parent).free < MIN_FREE_BYTES:
        asset["download"] = "skipped: 40 GiB free-space reserve reached"
        return asset
    if destination.exists() and destination.stat().st_size:
        asset["download"] = "existing"
        asset["path"] = str(destination)
        return asset
    partial = destination.with_suffix(destination.suffix + ".part")
    try:
        with requests.get(
            asset["url"],
            timeout=(15, 120),
            allow_redirects=True,
            stream=True,
            headers={"User-Agent": USER_AGENT},
        ) as response:
            response.raise_for_status()
            with partial.open("wb") as output:
                for chunk in response.iter_content(1024 * 1024):
                    if chunk:
                        output.write(chunk)
        partial.replace(destination)
        asset["download"] = "downloaded"
        asset["path"] = str(destination)
    except Exception as exc:
        partial.unlink(missing_ok=True)
        asset["download"] = f"failed: {type(exc).__name__}: {exc}"
    return asset


def clone_repository(course: str, url: str, destination: Path) -> dict:
    result = {"course": course, "url": url, "path": str(destination)}
    if destination.exists() and any(destination.iterdir()):
        result["status"] = "existing"
        return result
    shutil.rmtree(destination, ignore_errors=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ["git", "clone", "--depth", "1", url, str(destination)],
            check=True,
            timeout=900,
        )
        revision = subprocess.run(
            ["git", "-C", str(destination), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        shutil.rmtree(destination / ".git", ignore_errors=True)
        result.update({"status": "cloned", "revision": revision})
    except Exception as exc:
        shutil.rmtree(destination, ignore_errors=True)
        result["status"] = f"failed: {type(exc).__name__}: {exc}"
    return result


def select_links(pages: list[dict]) -> tuple[dict[str, dict], dict[str, list[dict]]]:
    assets: dict[str, dict] = {course: {} for course in COURSES}
    external: dict[str, list[dict]] = {course: [] for course in COURSES}
    for page in pages:
        for link in page["links"]:
            kind = classify_link(link)
            if kind == "asset":
                existing = assets[page["course"]].setdefault(link["url"], dict(link))
                if not existing.get("text") and link.get("text"):
                    existing["text"] = link["text"]
            elif kind:
                external[page["course"]].append({**link, "kind": kind})
    for course in external:
        unique = {}
        for link in external[course]:
            unique.setdefault(link["url"], link)
        external[course] = sorted(unique.values(), key=lambda item: item["url"])
    return assets, external


def collect() -> tuple[list[dict], dict[str, dict], dict[str, list[dict]], list[dict]]:
    pairs = [(course, url) for course, spec in COURSES.items() for url in spec["pages"]]
    # Sequential page collection reuses the TLS connection and avoids the
    # aggressive throttling that games-cn.org applies to request bursts.
    pages = [fetch_page(*pair) for pair in pairs]
    for index, page in enumerate(pages):
        if page["error"]:
            pages[index] = fetch_page(page["course"], page["source_url"])
    assets, external = select_links(pages)
    asset_pairs = [
        (course, url) for course, links in assets.items() for url in sorted(links)
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as executor:
        inspected = list(executor.map(inspect_asset, asset_pairs))
    by_key = {(item["course"], item["url"]): item for item in inspected}
    for course, links in assets.items():
        for url, link in links.items():
            link.update(by_key[(course, url)])
    return pages, assets, external, inspected


def print_audit(pages: list[dict], assets: dict[str, dict], inspected: list[dict]) -> None:
    print("Official GAMES material audit", flush=True)
    total = 0
    total_files = 0
    for course in COURSES:
        course_assets = list(assets[course].values())
        known = sum(item["bytes"] for item in course_assets)
        unknown = sum(not item["bytes"] for item in course_assets)
        total += known
        total_files += len(course_assets)
        print(
            f"GAMES{course}: {len(course_assets):3d} files, "
            f"{human_size(known):>10}, {unknown} unknown",
            flush=True,
        )
    failed_pages = [page for page in pages if page["error"]]
    failed_assets = [item for item in inspected if item["error"]]
    print(
        f"TOTAL: {total_files} files, {human_size(total)}, "
        f"{len(failed_pages)} page errors, {len(failed_assets)} asset probe errors",
        flush=True,
    )
    for page in failed_pages:
        print(
            f"PAGE ERROR GAMES{page['course']} {page['source_url']}: {page['error']}",
            flush=True,
        )


def ingest(
    root: Path,
    pages: list[dict],
    assets: dict[str, dict],
    external: dict[str, list[dict]],
) -> dict:
    page_errors = [page for page in pages if page["error"]]
    if page_errors:
        raise RuntimeError(
            f"incomplete page collection: {len(page_errors)} source page(s) failed"
        )
    raw_dir = root / "raw" / "games-courses"
    asset_root = raw_dir / "assets"
    raw_dir.mkdir(parents=True, exist_ok=True)
    total_known = sum(item["bytes"] for links in assets.values() for item in links.values())
    if total_known > MAX_TOTAL_BYTES:
        raise RuntimeError(
            f"Known assets total {human_size(total_known)}, exceeding the 15 GiB safety cap"
        )
    page_map = {course: [] for course in COURSES}
    for page in pages:
        page_map[page["course"]].append(page)

    downloaded = []
    for course in COURSES:
        used: dict[str, str] = {}
        course_dir = asset_root / f"games{course}"
        print(f"Downloading GAMES{course} ({len(assets[course])} files)", flush=True)
        jobs = []
        for url in sorted(assets[course]):
            item = assets[course][url]
            name = safe_asset_name(url, used)
            jobs.append((item, course_dir / name, name))
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            course_results = list(
                executor.map(lambda job: download_asset(job[0], job[1]), jobs)
            )
        for result, job in zip(course_results, jobs):
            name = job[2]
            result["name"] = name
        downloaded.extend(course_results)
        assets[course] = {item["url"]: item for item in course_results}

    repositories = []
    for course, urls in REPOSITORIES.items():
        for url in urls:
            name = Path(urlparse(url).path).stem
            destination = asset_root / f"games{course}" / "repositories" / name
            print(f"Archiving repository for GAMES{course}: {url}", flush=True)
            repositories.append(clone_repository(course, url, destination))

    for course, spec in COURSES.items():
        manifest = raw_dir / f"games{course}-official-course-materials.md"
        if manifest.exists():
            print(f"Preserving immutable raw manifest: {manifest}", flush=True)
            continue
        lines = [
            f"# GAMES{course}: {spec['title']} — Official Course Materials",
            "",
            f"> Source: {spec['pages'][0]}",
            f"> Collected: {COLLECTED}",
            "> Published: Unknown",
            "",
            "This file preserves cleaned snapshots of the official course pages and a "
            "provenance list for every linked document discovered during collection.",
            "",
        ]
        for index, page in enumerate(page_map[course], start=1):
            lines.extend([f"## Source snapshot {index}", "", f"Source URL: {page['final_url']}", ""])
            if page["error"]:
                lines.extend([f"Collection error: {page['error']}", ""])
            else:
                lines.extend([html_to_markdown(page["html"]), ""])
        lines.extend(["## Downloaded and linked files", ""])
        if not assets[course]:
            lines.extend(["No directly linked document/archive files were exposed by the pages.", ""])
        for item in assets[course].values():
            label = clean_space(item.get("text", "")) or item["name"]
            status = item.get("download", "not downloaded")
            if item.get("path"):
                rel = Path(item["path"]).relative_to(raw_dir).as_posix()
                lines.append(
                    f"- [{label}]({rel}) — [original URL]({item['url']}) — "
                    f"{human_size(Path(item['path']).stat().st_size)}"
                )
            else:
                lines.append(
                    f"- [{label}]({item['url']}) — {human_size(item['bytes'])}; {status}"
                )
        lines.extend(["", "## Source repositories", ""])
        course_repositories = [item for item in repositories if item["course"] == course]
        if not course_repositories:
            lines.extend(["No course-associated source repository was archived.", ""])
        for item in course_repositories:
            if item["status"] in {"cloned", "existing"}:
                rel = Path(item["path"]).relative_to(raw_dir).as_posix()
                revision = item.get("revision", "previously archived snapshot")
                lines.append(
                    f"- [Local source snapshot]({rel}/) — [upstream]({item['url']}) — "
                    f"revision `{revision}`"
                )
            else:
                lines.append(f"- [Upstream repository]({item['url']}) — {item['status']}")
        lines.extend(["", "## Video, code, homework, and external resource links", ""])
        if not external[course]:
            lines.extend(["No additional external resource links were detected.", ""])
        for link in external[course]:
            label = link["text"] or link["url"]
            lines.append(f"- **{link['kind'].title()}:** [{label}]({link['url']})")
        manifest.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    report = {
        "collected": COLLECTED,
        "courses": len(COURSES),
        "pages": len(pages),
        "assets": len(downloaded),
        "downloaded": sum(item.get("download") == "downloaded" for item in downloaded),
        "existing": sum(item.get("download") == "existing" for item in downloaded),
        "failed_or_skipped": sum(
            item.get("download") not in {"downloaded", "existing"} for item in downloaded
        ),
        "repositories": len(repositories),
        "repositories_archived": sum(
            item["status"] in {"cloned", "existing"} for item in repositories
        ),
        "repository_errors": [
            item for item in repositories if item["status"] not in {"cloned", "existing"}
        ],
        "local_bytes": sum(
            Path(item["path"]).stat().st_size
            for item in downloaded
            if item.get("path") and Path(item["path"]).exists()
        ),
        "page_errors": [
            {"course": page["course"], "url": page["source_url"], "error": page["error"]}
            for page in pages
            if page["error"]
        ],
    }
    (raw_dir / "ingest-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--audit", action="store_true", help="inspect URLs and sizes only")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    pages, assets, external, inspected = collect()
    print_audit(pages, assets, inspected)
    if args.audit:
        return 0
    report = ingest(args.root.resolve(), pages, assets, external)
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
