#!/usr/bin/env python3
"""Offline integrity auditor for recovered GAMES assignment sources.

Network acquisition is intentionally kept separate from auditing: upstream
bytes are copied once into ``raw/`` and then treated as immutable evidence.
The companion JSON ledger records provenance and hashes; this command checks
that ledger without contacting the network.
"""

from __future__ import annotations

import argparse
from datetime import date
import fnmatch
import hashlib
import io
import json
import mmap
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from urllib.parse import unquote, urlsplit, urlunsplit
import zipfile
import zlib


MIN_FREE_BYTES = 40 * 1024**3
RECORD_PATH = Path(
    "raw/games-courses/2026-07-15-games-assignment-source-recovery.md"
)
LEDGER_PATH = Path(
    "raw/games-courses/2026-07-15-games-assignment-source-recovery.json"
)
SUPPLEMENTAL_LEDGER_PATH = Path(
    "raw/games-courses/2026-07-15-games104-homework-branch-recovery.json"
)

SOURCE_SPECS = {
    "raw/games-courses/assets/games002/assignments/bunny.tar.gz": {
        "source": "https://graphics.stanford.edu/pub/3Dscanrep/bunny.tar.gz",
        "kind": "file",
        "validator": "tar.gz",
        "required_members": ("bunny/reconstruction/bun_zipper.ply",),
    },
    "raw/games-courses/assets/games101/assignments/pa0.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2020/02/pa0.zip",
        "kind": "file", "validator": "zip", "required_members": ("*pa0.pdf",),
    },
    "raw/games-courses/assets/games101/assignments/Assignment1.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2020/02/Assignment1.zip",
        "kind": "file", "validator": "zip", "required_members": ("*Assignment1.pdf",),
    },
    "raw/games-courses/assets/games101/assignments/Assignment2.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2020/03/Assignment2.zip",
        "kind": "file", "validator": "zip", "required_members": ("*Assignment2.pdf",),
    },
    "raw/games-courses/assets/games101/assignments/Assignment3.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2020/03/Assignment3.zip",
        "kind": "file", "validator": "zip", "required_members": ("*PA3.pdf",),
    },
    "raw/games-courses/assets/games101/assignments/Assignment4.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2020/03/Assignment4.zip",
        "kind": "file", "validator": "zip", "required_members": ("*assignment4.pdf",),
    },
    "raw/games-courses/assets/games101/assignments/Assignment5.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2020/03/Assignment5.zip",
        "kind": "file", "validator": "zip", "required_members": ("*assignment5.pdf",),
    },
    "raw/games-courses/assets/games101/assignments/PA6.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2020/03/PA6.zip",
        "kind": "file", "validator": "zip", "required_members": ("*PA6.pdf",),
    },
    "raw/games-courses/assets/games101/assignments/PA7-1.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2020/04/PA7-1.zip",
        "kind": "file", "validator": "zip", "required_members": ("*Assignment7.pdf",),
    },
    "raw/games-courses/assets/games101/assignments/assignment8.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2020/04/assignment8.zip",
        "kind": "file", "validator": "zip", "required_members": ("*assignment8.pdf",),
    },
    "raw/games-courses/assets/games101/assignments/Final_Project.pdf": {
        "source": "https://games-cn.org/wp-content/uploads/2020/04/Final_Project.pdf",
        "kind": "file", "validator": "pdf", "required_members": (),
    },
    "raw/games-courses/assets/games103/repositories/GAMES103/HW2/cloth.unitypackage": {
        "source": "https://community-1252524126.file.myqcloud.com/file/ecommunity-50569124.unitypackage",
        "kind": "file", "validator": "unitypackage", "required_members": ("*/pathname",),
    },
    "raw/games-courses/assets/games103/repositories/GAMES103/HW3/house.unitypackage": {
        "source": "https://community-1252524126.file.myqcloud.com/file/ecommunity-83572220.unitypackage",
        "kind": "file", "validator": "unitypackage", "required_members": ("*/pathname",),
    },
    "raw/games-courses/assets/games104/assignments/PA01：Build and Run Pilot Engine.pdf": {
        "source": "https://cdn.boomingtech.com/games104_static/upload/PA01%EF%BC%9ABuild%20and%20Run%20Pilot%20Engine.pdf",
        "kind": "file", "validator": "pdf", "required_members": (),
    },
    "raw/games-courses/assets/games104/assignments/PA02：Rendering.pdf": {
        "source": "https://cdn.boomingtech.com/games104_static/upload/PA02%EF%BC%9ARendering.pdf",
        "kind": "file", "validator": "pdf", "required_members": (),
    },
    "raw/games-courses/assets/games104/assignments/PA03：Animation and Physics.pdf": {
        "source": "https://cdn.boomingtech.com/games104_static/upload/PA03%EF%BC%9AAnimation%20and%20Physics.pdf",
        "kind": "file", "validator": "pdf", "required_members": (),
    },
    "raw/games-courses/assets/games104/assignments/PA04：Tool Chains.pdf": {
        "source": "https://cdn.boomingtech.com/games104_static/upload/PA04%EF%BC%9ATool%20Chains.pdf",
        "kind": "file", "validator": "pdf", "required_members": (),
    },
    "raw/games-courses/assets/games104/repositories/Piccolo": {
        "source": "https://github.com/BoomingTech/Piccolo.git",
        "kind": "directory", "validator": "repository",
        "required_members": ("CMakeLists.txt", "README.md", "engine/source"),
        "commit": "214542257eeda28b09495fe38910d42fa2ba48b4",
    },
    "raw/games-courses/assets/games105/repositories/GAMES-105": {
        "source": "https://github.com/GAMES-105/GAMES-105.git",
        "kind": "directory", "validator": "repository",
        "required_members": ("lab1/README.md", "lab2/README.md", "labS/README.md", "labS/material/test.bam", "lab3/README.md"),
        "additional_sources": ("https://disk.pku.edu.cn/link/AAF8EDBD6542AE4C02BD8A0909FE03FC5D",),
        "additional_source_metadata": {
            "https://disk.pku.edu.cn/link/AAF8EDBD6542AE4C02BD8A0909FE03FC5D": {
                "sha256": "6a4ff2cb6c7e447076a24496c9b25d64f1f21ff61280e488d8fa10bb63f052a6",
            },
        },
        "commit": "442b13ad9c50544889236d6541358c9c752f8458",
    },
    "raw/games-courses/assets/games106/repositories/games106": {
        "source": "https://github.com/dodoleon/games106.git",
        "kind": "directory", "validator": "repository",
        "required_members": ("homework/homework0/homework0.cpp", "homework/homework1/homework1.cpp", "homework/homework2/homework2.cpp", "homework/homework4/homework4.cpp", "homework/homework5/homework5.cpp", "data/models/sponza/sponza.gltf", "data/models/cerberus/cerberus.gltf", "data/buster_drone/busterDrone.gltf"),
        "additional_sources": ("https://github.com/SaschaWillems/Vulkan-Assets.git",),
        "additional_source_metadata": {
            "https://github.com/SaschaWillems/Vulkan-Assets.git": {
                "commit": "a27c0e584434d59b7c7a714e9180eefca6f0ec4b",
            },
        },
        "commit": "3893e571fbb2f55590d17e15eb80e4c032ecd9b8",
    },
    "raw/games-courses/assets/games106/repositories/GAMES106-HW5": {
        "source": "https://github.com/Chaphlagical/GAMES106-HW5.git",
        "kind": "directory", "validator": "repository",
        "required_members": ("CMakeLists.txt", "HW5_Readme.pdf", "src"),
        "commit": "0cbd80a2f7b40d041553fd5629e37af5c8bc8102",
    },
    "raw/games-courses/assets/games202/assignments/HW0.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2021/03/HW0.zip",
        "kind": "file", "validator": "zip", "required_members": ("*assignment.pdf",),
    },
    "raw/games-courses/assets/games202/assignments/hw1.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2021/03/hw1.zip",
        "kind": "file", "validator": "zip", "required_members": ("*assignment1.pdf",),
    },
    "raw/games-courses/assets/games202/assignments/GAMES202_Assignment2.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2021/04/GAMES202_Assignment2.zip",
        "kind": "file", "validator": "zip", "required_members": ("Assignment2/assignment2.pdf",),
    },
    "raw/games-courses/assets/games202/assignments/GAMES202_homework3.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2021/05/GAMES202_homework3.zip",
        "kind": "file", "validator": "zip", "required_members": ("homework3/assignment3.pdf",),
    },
    "raw/games-courses/assets/games202/assignments/GAMES202-homework4.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2021/06/GAMES202-homework4.zip",
        "kind": "file", "validator": "zip", "required_members": ("homework4/assignment4.pdf",),
    },
    "raw/games-courses/assets/games202/assignments/GAMES202-homework5.zip": {
        "source": "https://games-cn.org/wp-content/uploads/2021/08/GAMES202-homework5.zip",
        "kind": "file", "validator": "zip", "required_members": ("*assignment.pdf",),
    },
    "raw/games-courses/assets/games401/repositories/peridyno-homework1": {
        "source": "https://github.com/peridyno/peridyno.git",
        "kind": "directory", "validator": "repository",
        "required_members": ("CMakeLists.txt", "tests/Cuda/Homework/RemoveDuplicates.cu", "tests/Cuda/Homework/main.cpp"),
        "commit": "8126fe2ee7f44f40acb5378abddae0298ff287ec",
    },
}

PRIMARY_EXPECTED_PATHS = tuple(SOURCE_SPECS)
PICCOLO_SOURCE = "https://github.com/BoomingTech/Piccolo.git"
SUPPLEMENTAL_COLLECTION_DATE = "2026-07-15"
SUPPLEMENTAL_REASON = (
    "The official repository publishes assignment-specific GAMES104 starter "
    "branches; PA01-PA03 are distinct from the previously preserved PA04 tree."
)
SUPPLEMENTAL_PICCOLO_SPECS = {
    "raw/games-courses/assets/games104/repositories/Piccolo-homework01-build": {
        "source": PICCOLO_SOURCE,
        "kind": "directory",
        "validator": "repository",
        "required_members": ("CMakeLists.txt", "README.md", "engine/source"),
        "assignment": "PA01",
        "ref": "games104/homework01-build",
        "commit": "ffa910856f9f9869d1d02bde7f22362d8a50b312",
        "git_tree": "bedc46e650caf404eedd3cc45e01605a67fe4251",
        "published": "2022-04-22T10:32:11+08:00",
        "size_bytes": 482370204,
        "file_count": 2881,
        "sha256": "30ad6104fd65480e279942075caf06ad236c3a636fc0af2c3ade94221ca23c29",
    },
    "raw/games-courses/assets/games104/repositories/Piccolo-homework02-rendering": {
        "source": PICCOLO_SOURCE,
        "kind": "directory",
        "validator": "repository",
        "required_members": ("CMakeLists.txt", "README.md", "engine/source"),
        "assignment": "PA02",
        "ref": "games104/homework02-rendering",
        "commit": "381c55486ccec3c50e1adca6cdeb08405fc2d816",
        "git_tree": "d977889aa5d945b5e20d6f0a37b3cdd5bf3ed3b2",
        "published": "2022-04-29T12:09:04-07:00",
        "size_bytes": 482610414,
        "file_count": 2908,
        "sha256": "6b89a88a43be019bd795c87bf65c2db0be028ce1eb430b9ac65930b47b9d9501",
    },
    "raw/games-courses/assets/games104/repositories/Piccolo-homework03-animation-physics": {
        "source": PICCOLO_SOURCE,
        "kind": "directory",
        "validator": "repository",
        "required_members": ("CMakeLists.txt", "README.md", "engine/source"),
        "assignment": "PA03",
        "ref": "games104/homework03-animation-physics",
        "commit": "b46af1a2b998b5976063b7a6b091cdd1bb62ccca",
        "git_tree": "c315e102a362e9d035837d11e45932600d7a8b6e",
        "published": "2022-06-03T23:43:18+08:00",
        "size_bytes": 497780445,
        "file_count": 3695,
        "sha256": "11a8f99fd5e71929f0f25119b74bf14b3cd8a6075921d076ff58abc1b6acd22c",
    },
}
SOURCE_SPECS.update(SUPPLEMENTAL_PICCOLO_SPECS)

EXPECTED_PATHS = tuple(SOURCE_SPECS)
SOURCE_BY_PATH = {path: spec["source"] for path, spec in SOURCE_SPECS.items()}
KIND_BY_PATH = {path: spec["kind"] for path, spec in SOURCE_SPECS.items()}

EXPECTED_COUNTS = {
    "002": 1,
    "101": 10,
    "103": 2,
    "104": 8,
    "105": 1,
    "106": 2,
    "202": 6,
    "401": 1,
}

ALLOWED_URLS = {spec["source"] for spec in SOURCE_SPECS.values()} | {
    "https://games-cn.org/forums/topic/allhw/",
    "https://disk.pku.edu.cn/link/AAF8EDBD6542AE4C02BD8A0909FE03FC5D",
    "https://github.com/SaschaWillems/Vulkan-Assets.git",
    "https://games-cn.org/forums/topic/games202zuoyehuizong/",
    "https://pan.baidu.com/s/1HojLh4-edPqUS07R3qAdPg",
    "https://github.com/peridyno/peridyno/archive/refs/heads/homework1.zip",
}


def _canonical_url(url: str) -> str:
    parts = urlsplit(url.strip())
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path, parts.query, ""))


_CANONICAL_ALLOWED_URLS = {_canonical_url(url) for url in ALLOWED_URLS}


def is_allowed_url(url: str) -> bool:
    """Return whether *url* is one of the audited official upstreams."""

    return _canonical_url(url) in _CANONICAL_ALLOWED_URLS


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_tree(path: Path) -> str:
    """Hash a source tree deterministically, including paths and symlinks."""

    digest = hashlib.sha256()
    for item in sorted(path.rglob("*"), key=lambda candidate: candidate.as_posix()):
        relative = item.relative_to(path).as_posix().encode("utf-8")
        mode = item.lstat().st_mode & 0o7777
        mode_bytes = f"{mode:04o}".encode("ascii")
        if item.is_symlink():
            digest.update(b"L\0" + mode_bytes + b"\0" + relative + b"\0")
            digest.update(item.readlink().as_posix().encode("utf-8") + b"\0")
        elif item.is_file():
            digest.update(b"F\0" + mode_bytes + b"\0" + relative + b"\0")
            digest.update(bytes.fromhex(sha256_file(item)))
        elif item.is_dir():
            digest.update(b"D\0" + mode_bytes + b"\0" + relative + b"\0")
    return digest.hexdigest()


MAX_EXPANDED_BYTES = 8 * 1024**3
MAX_COMPRESSION_RATIO = 10_000

GAMES106_ASSET_ALLOWLIST = (
    "data/Roboto-Medium.ttf",
    "data/models/sponza/10381718147657362067.ktx",
    "data/models/sponza/10388182081421875623.ktx",
    "data/models/sponza/11474523244911310074.ktx",
    "data/models/sponza/11490520546946913238.ktx",
    "data/models/sponza/12501374198249454378.ktx",
    "data/models/sponza/13982482287905699490.ktx",
    "data/models/sponza/14118779221266351425.ktx",
    "data/models/sponza/14170708867020035030.ktx",
    "data/models/sponza/14267839433702832875.ktx",
    "data/models/sponza/14650633544276105767.ktx",
    "data/models/sponza/15295713303328085182.ktx",
    "data/models/sponza/15722799267630235092.ktx",
    "data/models/sponza/16275776544635328252.ktx",
    "data/models/sponza/16299174074766089871.ktx",
    "data/models/sponza/17876391417123941155.ktx",
    "data/models/sponza/2051777328469649772.ktx",
    "data/models/sponza/2185409758123873465.ktx",
    "data/models/sponza/2299742237651021498.ktx",
    "data/models/sponza/2374361008830720677.ktx",
    "data/models/sponza/2775690330959970771.ktx",
    "data/models/sponza/2969916736137545357.ktx",
    "data/models/sponza/332936164838540657.ktx",
    "data/models/sponza/3628158980083700836.ktx",
    "data/models/sponza/3827035219084910048.ktx",
    "data/models/sponza/4477655471536070370.ktx",
    "data/models/sponza/4601176305987539675.ktx",
    "data/models/sponza/4675343432951571524.ktx",
    "data/models/sponza/4910669866631290573.ktx",
    "data/models/sponza/4975155472559461469.ktx",
    "data/models/sponza/5061699253647017043.ktx",
    "data/models/sponza/5792855332885324923.ktx",
    "data/models/sponza/5823059166183034438.ktx",
    "data/models/sponza/6047387724914829168.ktx",
    "data/models/sponza/6151467286084645207.ktx",
    "data/models/sponza/6593109234861095314.ktx",
    "data/models/sponza/6667038893015345571.ktx",
    "data/models/sponza/6772804448157695701.ktx",
    "data/models/sponza/7056944414013900257.ktx",
    "data/models/sponza/7268504077753552595.ktx",
    "data/models/sponza/7441062115984513793.ktx",
    "data/models/sponza/755318871556304029.ktx",
    "data/models/sponza/759203620573749278.ktx",
    "data/models/sponza/7645212358685992005.ktx",
    "data/models/sponza/8006627369776289000.ktx",
    "data/models/sponza/8481240838833932244.ktx",
    "data/models/sponza/8750083169368950601.ktx",
    "data/models/sponza/8773302468495022225.ktx",
    "data/models/sponza/9288698199695299068.ktx",
    "data/models/sponza/README.md",
    "data/models/sponza/sponza.bin",
    "data/models/sponza/sponza.gltf",
    "data/models/sponza/white.ktx",
    "data/models/cube.gltf",
    "data/models/sphere.gltf",
    "data/models/teapot.gltf",
    "data/models/torusknot.gltf",
    "data/models/venus.gltf",
    "data/textures/cubemap_yokohama_rgba.ktx",
    "data/models/cerberus/albedo.ktx",
    "data/models/cerberus/ao.ktx",
    "data/models/cerberus/ao_b.ktx",
    "data/models/cerberus/cerberus.gltf",
    "data/models/cerberus/metallic.ktx",
    "data/models/cerberus/normal.ktx",
    "data/models/cerberus/roughness.ktx",
    "data/textures/hdr/gcanyon_cube.ktx",
)
GAMES106_GLTF_ENTRYPOINTS = (
    "data/models/sponza/sponza.gltf",
    "data/models/cerberus/cerberus.gltf",
    "data/models/cube.gltf",
    "data/models/sphere.gltf",
    "data/models/teapot.gltf",
    "data/models/torusknot.gltf",
    "data/models/venus.gltf",
    "data/buster_drone/busterDrone.gltf",
)
GAMES106_ASSET_TOTAL_BYTES = 427_504_709
GAMES106_EXPECTED_KTX_FILES = 57
GAMES106_EXPECTED_EXTERNAL_URIS = 63
KTX1_MAGIC = b"\xABKTX 11\xBB\r\n\x1A\n"
KTX2_MAGIC = b"\xABKTX 20\xBB\r\n\x1A\n"


def _normalized_member_name(name: str) -> str | None:
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        return None
    path = PurePosixPath(normalized)
    if not path.parts or ".." in path.parts:
        return None
    return path.as_posix()


def _is_appledouble_path(name: str) -> bool:
    """Identify macOS ZIP metadata without treating it as assignment content."""

    parts = PurePosixPath(name).parts
    return "__MACOSX" in parts or any(part.startswith("._") for part in parts)


def _missing_member_patterns(names: list[str], patterns: tuple[str, ...]) -> list[str]:
    return [
        pattern
        for pattern in patterns
        if not any(fnmatch.fnmatch(name, pattern) for name in names)
    ]


def _minimum_pdf_structure(path: Path, label: str) -> list[str]:
    """Perform a bounded, dependency-free PDF object-graph sanity check.

    This is intentionally a minimum fallback rather than a replacement for a
    conforming PDF parser.  It authenticates the final cross-reference target,
    resolves the trailer's catalog object, requires a page-tree reference, and
    requires at least one direct page object.  Those checks reject HTML/login
    bodies and header/EOF-only impostors when ``pdfinfo`` is unavailable.
    """

    def issue(detail: str) -> list[str]:
        return [f"PDF minimum structure check failed ({detail}): {label}"]

    def compressed_objects(payload: mmap.mmap) -> dict[tuple[bytes, bytes], bytes]:
        """Decode bounded Flate ``/ObjStm`` containers used by PDF 1.5+."""

        decoded: dict[tuple[bytes, bytes], bytes] = {}
        object_header = re.compile(
            rb"(?m)(?:^|[\r\n])[ \t]*(\d+)\s+(\d+)\s+obj\b"
        )
        for match in object_header.finditer(payload):
            search_end = min(len(payload), match.end() + 65_536)
            stream_match = re.search(
                rb"\bstream(?:\r\n|\r|\n)", payload[match.end() : search_end]
            )
            if stream_match is None:
                continue
            stream_keyword = match.end() + stream_match.start()
            dictionary = payload[match.end() : stream_keyword]
            if not re.search(rb"/Type\s*/ObjStm\b", dictionary):
                continue
            count_match = re.search(rb"/N\s+(\d+)\b", dictionary)
            first_match = re.search(rb"/First\s+(\d+)\b", dictionary)
            length_match = re.search(rb"/Length\s+(\d+)\b", dictionary)
            if not (count_match and first_match and length_match):
                continue
            if not re.search(rb"/Filter\s*/FlateDecode\b", dictionary):
                continue
            count = int(count_match.group(1))
            first = int(first_match.group(1))
            compressed_length = int(length_match.group(1))
            if count <= 0 or count > 1_000_000 or compressed_length <= 0:
                continue
            stream_start = match.end() + stream_match.end()
            stream_end = stream_start + compressed_length
            if stream_end > len(payload):
                continue
            try:
                inflater = zlib.decompressobj()
                expanded = inflater.decompress(
                    payload[stream_start:stream_end], 64 * 1024**2 + 1
                )
                expanded += inflater.flush()
            except zlib.error:
                continue
            if len(expanded) > 64 * 1024**2 or first > len(expanded):
                continue
            header_numbers = re.findall(rb"\d+", expanded[:first])
            if len(header_numbers) != 2 * count:
                continue
            numbers = [
                (header_numbers[index], int(header_numbers[index + 1]))
                for index in range(0, len(header_numbers), 2)
            ]
            object_data = expanded[first:]
            offsets = [offset for _, offset in numbers]
            if offsets != sorted(offsets) or any(
                offset < 0 or offset > len(object_data) for offset in offsets
            ):
                continue
            for index, (number, offset) in enumerate(numbers):
                end = offsets[index + 1] if index + 1 < len(offsets) else len(object_data)
                decoded[(number, b"0")] = object_data[offset:end]
        return decoded

    try:
        with path.open("rb") as handle:
            with mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as payload:
                tail_start = max(0, len(payload) - 65_536)
                tail = payload[tail_start:]
                starts = list(
                    re.finditer(rb"startxref\s+(\d+)\s+%%EOF", tail)
                )
                if not starts:
                    return issue("missing final startxref")
                xref_offset = int(starts[-1].group(1))
                if xref_offset < 0 or xref_offset >= len(payload):
                    return issue("startxref offset is outside the file")

                root_reference: tuple[bytes, bytes] | None = None
                visited: set[int] = set()
                current_offset = xref_offset
                for _ in range(32):
                    if current_offset in visited or not 0 <= current_offset < len(payload):
                        return issue("invalid cross-reference chain")
                    visited.add(current_offset)
                    marker = payload[current_offset : min(len(payload), current_offset + 65_536)]
                    stripped = marker.lstrip(b"\x00\t\n\x0c\r ")
                    if stripped.startswith(b"xref"):
                        if not re.match(rb"xref\s+\d+\s+\d+", stripped):
                            return issue("malformed cross-reference table")
                        trailer_at = payload.find(b"trailer", current_offset)
                        if trailer_at < 0:
                            return issue("cross-reference table has no trailer")
                        section = payload[
                            trailer_at : min(len(payload), trailer_at + 262_144)
                        ]
                    else:
                        stream_at = stripped.find(b"stream")
                        if stream_at < 0:
                            return issue("startxref does not identify xref data")
                        section = stripped[:stream_at]
                        if not re.search(rb"/Type\s*/XRef\b", section):
                            return issue("startxref object is not an xref stream")
                        if not re.search(rb"/Size\s+\d+\b", section) or not re.search(
                            rb"/W\s*\[", section
                        ):
                            return issue("xref stream lacks Size/W metadata")

                    root_match = re.search(
                        rb"/Root\s+(\d+)\s+(\d+)\s+R\b", section
                    )
                    if root_match:
                        root_reference = (root_match.group(1), root_match.group(2))
                        break
                    previous = re.search(rb"/Prev\s+(\d+)\b", section)
                    if not previous:
                        return issue("xref trailer has no catalog reference")
                    current_offset = int(previous.group(1))
                if root_reference is None:
                    return issue("cross-reference chain is too deep")

                object_header = re.compile(
                    rb"(?m)(?:^|[\r\n])[ \t]*"
                    + re.escape(root_reference[0])
                    + rb"\s+"
                    + re.escape(root_reference[1])
                    + rb"\s+obj\b"
                )
                catalog_match = object_header.search(payload)
                packed_objects: dict[tuple[bytes, bytes], bytes] | None = None
                if catalog_match is None:
                    packed_objects = compressed_objects(payload)
                    catalog = packed_objects.get(root_reference, b"")
                    if not catalog:
                        return issue("catalog object is not resolvable")
                else:
                    catalog_end = payload.find(b"endobj", catalog_match.end())
                    if (
                        catalog_end < 0
                        or catalog_end - catalog_match.end() > 4 * 1024**2
                    ):
                        return issue("catalog object is unterminated")
                    catalog = payload[catalog_match.end() : catalog_end]
                if not re.search(rb"/Type\s*/Catalog\b", catalog):
                    return issue("trailer Root is not a catalog")
                if not re.search(rb"/Pages\s+\d+\s+\d+\s+R\b", catalog):
                    return issue("catalog has no page-tree reference")

                indirect_object = re.compile(
                    rb"(?m)(?:^|[\r\n])[ \t]*\d+\s+\d+\s+obj\b"
                )
                for candidate in indirect_object.finditer(payload):
                    object_end = payload.find(b"endobj", candidate.end())
                    if object_end < 0 or object_end - candidate.end() > 4 * 1024**2:
                        continue
                    body = payload[candidate.end() : object_end]
                    stream_at = body.find(b"stream")
                    dictionary = body if stream_at < 0 else body[:stream_at]
                    if re.search(rb"/Type\s*/Page\b", dictionary) and re.search(
                        rb"/Parent\s+\d+\s+\d+\s+R\b", dictionary
                    ):
                        return []
                if packed_objects is None:
                    packed_objects = compressed_objects(payload)
                for body in packed_objects.values():
                    if re.search(rb"/Type\s*/Page\b", body) and re.search(
                        rb"/Parent\s+\d+\s+\d+\s+R\b", body
                    ):
                        return []
                return issue("no direct page object")
    except (OSError, ValueError) as exc:
        return issue(f"cannot inspect file: {exc}")


def _validate_pdf_stream(stream, label: str) -> list[str]:
    """Validate a PDF stream without imposing an in-memory size exemption."""

    head = stream.read(8)
    if not head.startswith(b"%PDF-"):
        return [f"embedded PDF lacks header: {label}"]
    pdfinfo = shutil.which("pdfinfo")
    tail = head
    with tempfile.NamedTemporaryFile(suffix=".pdf") as temporary:
        temporary.write(head)
        while chunk := stream.read(1024 * 1024):
            tail = (tail + chunk)[-16_384:]
            temporary.write(chunk)
        if b"%%EOF" not in tail:
            return [f"embedded PDF lacks end marker: {label}"]
        temporary.flush()
        if not pdfinfo:
            return _minimum_pdf_structure(Path(temporary.name), label)
        completed = subprocess.run(
            [pdfinfo, temporary.name], capture_output=True, text=True, check=False
        )
    if completed.returncode:
        return [f"embedded PDF parse failed: {label}"]
    return []


def _validate_pdf_payload(payload: bytes, label: str) -> list[str]:
    """Compatibility wrapper used by small synthetic fixtures."""

    return _validate_pdf_stream(io.BytesIO(payload), label)


def validate_zip(path: Path, required_members: tuple[str, ...] = ()) -> list[str]:
    issues: list[str] = []
    try:
        with zipfile.ZipFile(path) as archive:
            infos = archive.infolist()
            if not infos:
                return ["ZIP archive is empty"]
            names: list[str] = []
            seen: set[str] = set()
            expanded = 0
            unsafe_expansion = False
            for info in infos:
                normalized = _normalized_member_name(info.filename)
                if normalized is None:
                    issues.append(f"unsafe ZIP member path: {info.filename}")
                    continue
                if normalized in seen:
                    issues.append(f"duplicate ZIP member path: {normalized}")
                seen.add(normalized)
                if not _is_appledouble_path(normalized):
                    names.append(normalized)
                if info.flag_bits & 0x1:
                    issues.append(f"encrypted ZIP member: {normalized}")
                unix_type = (info.external_attr >> 16) & 0o170000
                if unix_type == 0o120000:
                    issues.append(f"ZIP symlink is not allowed: {normalized}")
                expanded += info.file_size
                if expanded > MAX_EXPANDED_BYTES:
                    issues.append("ZIP expanded size exceeds safety cap")
                    unsafe_expansion = True
                    break
                if (
                    info.file_size > 1024 * 1024
                    and info.compress_size > 0
                    and info.file_size / info.compress_size > MAX_COMPRESSION_RATIO
                ):
                    issues.append(f"ZIP compression ratio exceeds safety cap: {normalized}")
                    unsafe_expansion = True
            for pattern in _missing_member_patterns(names, required_members):
                issues.append(f"ZIP is missing required member pattern: {pattern}")
            if not unsafe_expansion:
                bad_member = archive.testzip()
                if bad_member:
                    issues.append(f"ZIP CRC failure in {bad_member}")
                for info in infos:
                    normalized = _normalized_member_name(info.filename)
                    if (
                        normalized is not None
                        and not _is_appledouble_path(normalized)
                        and normalized.lower().endswith(".pdf")
                    ):
                        with archive.open(info) as stream:
                            issues.extend(_validate_pdf_stream(stream, normalized))
    except (OSError, zipfile.BadZipFile, RuntimeError, zlib.error) as exc:
        return [f"invalid ZIP: {exc}"]
    return issues


def _validate_tar_archive(
    archive: tarfile.TarFile,
    required_members: tuple[str, ...],
    compressed_size: int,
) -> list[str]:
    issues: list[str] = []
    members = archive.getmembers()
    if not members:
        return ["tar archive is empty"]
    names: list[str] = []
    seen: set[str] = set()
    expanded = 0
    regular_members: list[tuple[tarfile.TarInfo, str]] = []
    for member in members:
        if member.name in {".", "./"} and member.isdir():
            continue
        normalized = _normalized_member_name(member.name)
        if normalized is None:
            issues.append(f"unsafe tar member path: {member.name}")
            continue
        if normalized in seen:
            issues.append(f"duplicate tar member path: {normalized}")
        seen.add(normalized)
        names.append(normalized)
        if member.issym() or member.islnk():
            issues.append(f"tar links are not allowed: {normalized}")
            continue
        if not (member.isdir() or member.isfile()):
            issues.append(f"unsupported tar member type: {normalized}")
            continue
        if member.isfile():
            expanded += member.size
            if (
                expanded > MAX_EXPANDED_BYTES
                and not any("tar expanded size" in issue for issue in issues)
            ):
                issues.append("tar expanded size exceeds safety cap")
            regular_members.append((member, normalized))
    for pattern in _missing_member_patterns(names, required_members):
        issues.append(f"tar is missing required member pattern: {pattern}")
    unsafe_expansion = expanded > MAX_EXPANDED_BYTES
    if (
        expanded > 1024 * 1024
        and compressed_size > 0
        and expanded / compressed_size > MAX_COMPRESSION_RATIO
    ):
        issues.append("tar compression ratio exceeds safety cap")
        unsafe_expansion = True
    if not unsafe_expansion:
        for member, normalized in regular_members:
            stream = archive.extractfile(member)
            if stream is None:
                issues.append(f"cannot stream tar member: {normalized}")
            else:
                while stream.read(1024 * 1024):
                    pass
    return issues


def validate_unitypackage(
    path: Path, required_members: tuple[str, ...] = ("*/pathname",)
) -> list[str]:
    try:
        with tarfile.open(path, mode="r:gz") as archive:
            return _validate_tar_archive(archive, required_members, path.stat().st_size)
    except (OSError, tarfile.TarError) as exc:
        return [f"invalid Unity package: {exc}"]


def validate_tar_gz(path: Path, required_members: tuple[str, ...] = ()) -> list[str]:
    try:
        with tarfile.open(path, mode="r:gz") as archive:
            return _validate_tar_archive(archive, required_members, path.stat().st_size)
    except (OSError, tarfile.TarError) as exc:
        return [f"invalid tar.gz: {exc}"]


def validate_pdf(path: Path) -> list[str]:
    try:
        head = path.read_bytes()[:8]
    except OSError as exc:
        return [f"cannot read PDF: {exc}"]
    if not head.startswith(b"%PDF-"):
        return ["missing PDF header"]

    pdfinfo = shutil.which("pdfinfo")
    if pdfinfo:
        completed = subprocess.run(
            [pdfinfo, str(path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode:
            detail = (completed.stderr or completed.stdout).strip().splitlines()
            return [f"pdfinfo failed: {detail[-1] if detail else 'unknown error'}"]
    else:
        try:
            if b"%%EOF" not in path.read_bytes()[-16_384:]:
                return ["missing PDF end marker"]
        except OSError as exc:
            return [f"cannot read PDF: {exc}"]
        return _minimum_pdf_structure(path, path.name)
    return []


def find_nested_git(root: Path) -> list[Path]:
    return sorted(
        (path for path in root.rglob(".git") if path.exists()),
        key=lambda path: path.as_posix(),
    )


def require_free_space(free_bytes: int) -> None:
    if free_bytes < MIN_FREE_BYTES:
        raise RuntimeError(
            f"free-space floor is 40 GiB; only {free_bytes / 1024**3:.2f} GiB remain"
        )


def _safe_raw_relative(value: str) -> bool:
    path = PurePosixPath(value)
    return (
        bool(value)
        and not path.is_absolute()
        and ".." not in path.parts
        and path.parts[:2] == ("raw", "games-courses")
    )


def _load_ledger(path: Path) -> tuple[dict[str, dict], list[str]]:
    issues: list[str] = []
    if not path.is_file():
        return {}, [f"missing provenance ledger: {path}"]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {}, [f"invalid provenance ledger {path}: {exc}"]

    if not isinstance(payload, dict):
        return {}, ["provenance ledger root must be an object"]
    if type(payload.get("schema_version")) is not int or payload["schema_version"] != 1:
        issues.append("provenance ledger schema_version must be integer 1")
    ledger_collected = payload.get("collected")
    if not isinstance(ledger_collected, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}", ledger_collected
    ):
        issues.append("provenance ledger collected must be a valid YYYY-MM-DD date")
    else:
        try:
            date.fromisoformat(ledger_collected)
        except ValueError:
            issues.append("provenance ledger collected must be a valid YYYY-MM-DD date")
    artifacts = payload.get("artifacts")
    if not isinstance(artifacts, list):
        return {}, ["provenance ledger must contain an artifacts list"]
    indexed: dict[str, dict] = {}
    for entry in artifacts:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            issues.append("provenance artifact is missing a string path")
            continue
        artifact_path = entry["path"]
        if not _safe_raw_relative(artifact_path):
            issues.append(f"unsafe provenance path: {artifact_path}")
            continue
        if artifact_path not in SOURCE_SPECS:
            issues.append(f"unexpected provenance path: {artifact_path}")
            continue
        if artifact_path in indexed:
            issues.append(f"duplicate provenance entry: {artifact_path}")
            continue
        indexed[artifact_path] = entry
    return indexed, issues


def _valid_calendar_date(value: object) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _load_supplemental_ledger(path: Path) -> tuple[dict[str, dict], list[str]]:
    """Load and authenticate the immutable PA01--PA03 Piccolo ledger."""

    issues: list[str] = []
    if not path.is_file():
        return {}, [f"missing supplemental provenance ledger: {path}"]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {}, [f"invalid supplemental provenance ledger {path}: {exc}"]
    if not isinstance(payload, dict):
        return {}, ["supplemental provenance ledger root must be an object"]

    source = payload.get("source")
    if not isinstance(source, str) or _canonical_url(source) != _canonical_url(
        PICCOLO_SOURCE
    ):
        issues.append("supplemental Piccolo source mismatch")
    collected = payload.get("collected")
    if collected != SUPPLEMENTAL_COLLECTION_DATE:
        issues.append(
            "supplemental collected mismatch: "
            f"expected {SUPPLEMENTAL_COLLECTION_DATE}, got {collected!r}"
        )
    reason = payload.get("reason")
    if reason != SUPPLEMENTAL_REASON:
        issues.append("supplemental recovery reason mismatch")
    artifacts = payload.get("artifacts")
    if not isinstance(artifacts, list):
        return {}, issues + ["supplemental provenance must contain an artifacts list"]

    indexed: dict[str, dict] = {}
    exact_fields = (
        "assignment",
        "ref",
        "commit",
        "git_tree",
        "published",
        "size_bytes",
        "file_count",
        "sha256",
    )
    for raw_entry in artifacts:
        if not isinstance(raw_entry, dict) or not isinstance(raw_entry.get("path"), str):
            issues.append("supplemental artifact is missing a string path")
            continue
        relative = raw_entry["path"]
        if not _safe_raw_relative(relative):
            issues.append(f"unsafe supplemental provenance path: {relative}")
            continue
        spec = SUPPLEMENTAL_PICCOLO_SPECS.get(relative)
        if spec is None:
            issues.append(f"unexpected supplemental provenance path: {relative}")
            continue
        if relative in indexed:
            issues.append(f"duplicate supplemental provenance entry: {relative}")
            continue
        for field in exact_fields:
            if raw_entry.get(field) != spec[field]:
                issues.append(
                    f"supplemental {field} mismatch for {relative}: "
                    f"expected {spec[field]!r}, got {raw_entry.get(field)!r}"
                )
        entry = dict(raw_entry)
        entry["source"] = source
        entry["collected"] = collected
        entry["additional_sources"] = []
        indexed[relative] = entry
    missing = set(SUPPLEMENTAL_PICCOLO_SPECS) - set(indexed)
    for relative in sorted(missing):
        issues.append(f"missing supplemental provenance entry: {relative}")
    return indexed, issues


def _lexical_symlink_target_is_internal(root: Path, link: Path) -> bool:
    """Classify a relative link without following it or consulting target state."""

    target = link.readlink()
    if target.is_absolute():
        return False
    stack = list(link.parent.relative_to(root).parts)
    for part in target.parts:
        if part in {"", "."}:
            continue
        if part == "..":
            if not stack:
                return False
            stack.pop()
        else:
            stack.append(part)
    return True


def _source_size(path: Path) -> int:
    """Return logical bytes using target-independent symlink accounting.

    Regular file bytes are counted once.  A symlink record contributes its
    lstat size only when its lexical relative target remains in the snapshot;
    escaping SDK links are excluded whether or not their target happens to
    exist on the auditing host.  This preserves the archived ledger convention.
    """

    if path.is_file() and not path.is_symlink():
        return path.stat().st_size
    total = 0
    for item in path.rglob("*"):
        if item.is_symlink():
            if _lexical_symlink_target_is_internal(path, item):
                total += item.lstat().st_size
        elif item.is_file():
            total += item.stat().st_size
    return total


def _source_file_count(path: Path) -> int:
    return sum(1 for item in path.rglob("*") if item.is_file() and not item.is_symlink())


def _validate_record(
    path: Path,
    ledger: dict[str, dict] | None = None,
    ledger_collected: str | None = None,
) -> list[str]:
    if not path.is_file():
        return [f"missing human-readable recovery record: {RECORD_PATH}"]
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        return [f"cannot read recovery record: {exc}"]
    issues: list[str] = []
    metadata: dict[str, str] = {}
    for field in ("Source", "Collected", "Published"):
        match = re.search(rf"(?m)^{field}:\s+(.+?)\s*$", content)
        if not match:
            issues.append(f"recovery record is missing {field} metadata")
        else:
            metadata[field] = match.group(1)
    if metadata.get("Source") and not (
        "Official course sites" in metadata["Source"]
        and "companion JSON ledger" in metadata["Source"]
    ):
        issues.append("recovery record Source must identify official upstreams and ledger")
    collected = metadata.get("Collected")
    if collected is not None and not _valid_calendar_date(collected):
        issues.append("recovery record Collected must be a valid YYYY-MM-DD date")
    elif ledger_collected is not None and collected != ledger_collected:
        issues.append(
            "recovery record collection date does not match provenance ledger"
        )
    if metadata.get("Published") and not (
        "per-artifact" in metadata["Published"]
        and "companion JSON ledger" in metadata["Published"]
    ):
        issues.append("recovery record Published must defer to per-artifact evidence")
    for heading in ("## Resolved sources", "## Unresolved and gated sources"):
        if heading not in content:
            issues.append(f"recovery record is missing section: {heading}")

    if ledger is not None:
        rows: dict[str, dict[str, object]] = {}
        for line in content.splitlines():
            if not line.startswith("| `raw/games-courses/"):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) != 4:
                continue
            relative_match = re.fullmatch(r"`([^`]+)`", cells[0])
            hash_match = re.search(r"`([0-9a-f]{64})`", cells[2])
            commit_match = re.search(r"commit `([0-9a-f]{40})`", cells[2])
            source_match = re.fullmatch(r"\[upstream\]\((.+)\)", cells[3])
            try:
                size = int(cells[1].replace(",", ""))
            except ValueError:
                size = None
            if relative_match:
                relative = relative_match.group(1)
                if relative in rows:
                    issues.append(f"duplicate resolved table row for {relative}")
                    continue
                rows[relative] = {
                    "size_bytes": size,
                    "sha256": hash_match.group(1) if hash_match else None,
                    "commit": commit_match.group(1) if commit_match else None,
                    "source": source_match.group(1) if source_match else None,
                }
        expected_rows = set(PRIMARY_EXPECTED_PATHS)
        if set(rows) != expected_rows:
            issues.append(
                "recovery record resolved table path set does not match primary ledger"
            )
        for relative in sorted(expected_rows & set(rows) & set(ledger)):
            row = rows[relative]
            entry = ledger[relative]
            if row["size_bytes"] != entry.get("size_bytes"):
                issues.append(f"resolved table size mismatch for {relative}")
            if row["sha256"] != entry.get("sha256"):
                issues.append(f"resolved table hash mismatch for {relative}")
            if not isinstance(row["source"], str) or _canonical_url(
                row["source"]
            ) != _canonical_url(str(entry.get("source", ""))):
                issues.append(f"resolved table source mismatch for {relative}")
            if entry.get("commit") and row["commit"] != entry.get("commit"):
                issues.append(f"resolved table commit mismatch for {relative}")

    baidu_evidence = (
        "GAMES202 HW5",
        "`7h3z`",
        "`errno=0`",
        "`examples.zip`",
        "1,409,342,270 bytes",
        "`errno=2`",
        "the dataset was not retained",
        "logged-in Baidu download",
        "portable verification uses deterministic fixtures",
    )
    if any(fragment not in content for fragment in baidu_evidence):
        issues.append("recovery record is missing conservative Baidu evidence semantics")
    gated_courses = ("GAMES001", "GAMES003", "GAMES203", "GAMES204", "GAMES302")
    if any(course not in content for course in gated_courses):
        issues.append("recovery record is missing gated-course evidence semantics")
    return issues


def _validate_pinned_identifiers(
    relative: str, entry: dict, spec: dict
) -> list[str]:
    """Authenticate commits and separately acquired component identifiers."""

    issues: list[str] = []
    expected_commit = spec.get("commit")
    if expected_commit is not None and entry.get("commit") != expected_commit:
        issues.append(
            f"repository commit mismatch for {relative}: "
            f"expected {expected_commit}, got {entry.get('commit')!r}"
        )
    components = entry.get("additional_sources")
    if not isinstance(components, list):
        return issues
    by_source: dict[str, list[dict]] = {}
    source_labels: dict[str, str] = {}
    for component in components:
        if not isinstance(component, dict) or not isinstance(
            component.get("source"), str
        ):
            continue
        source = component["source"]
        canonical = _canonical_url(source)
        source_labels.setdefault(canonical, source)
        by_source.setdefault(canonical, []).append(component)
    for canonical, records in by_source.items():
        if len(records) > 1:
            issues.append(
                f"duplicate additional source record for {relative}: "
                f"{source_labels[canonical]}"
            )
    for source, expected in spec.get("additional_source_metadata", {}).items():
        records = by_source.get(_canonical_url(source), [])
        if not records:
            continue
        for component in records:
            for field, expected_value in expected.items():
                if component.get(field) != expected_value:
                    issues.append(
                        f"additional source {field} mismatch for {relative}: "
                        f"{source}; expected {expected_value}, got {component.get(field)!r}"
                    )
    return issues


def _safe_gltf_uri(root: Path, document: Path, uri: str) -> tuple[Path | None, str | None]:
    parts = urlsplit(uri)
    if parts.scheme or parts.netloc:
        return None, f"external glTF URI is not allowed: {uri}"
    decoded = unquote(parts.path)
    relative = PurePosixPath(decoded.replace("\\", "/"))
    if relative.is_absolute() or ".." in relative.parts:
        return None, f"unsafe glTF URI: {uri}"
    lexical_root = Path(os.path.abspath(root))
    candidate = Path(os.path.abspath(document.parent / Path(*relative.parts)))
    try:
        candidate_relative = candidate.relative_to(lexical_root)
    except ValueError:
        return None, f"glTF URI is lexically outside source tree: {uri}"
    cursor = lexical_root
    for part in candidate_relative.parts:
        cursor = cursor / part
        if cursor.is_symlink():
            return None, f"glTF URI dependency is a symlink: {uri}"
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError:
        return None, f"glTF URI resolves outside source tree: {uri}"
    return candidate, None


def _validate_games106_assets(root: Path) -> list[str]:
    """Validate the exact retained Vulkan asset set and all glTF dependencies."""

    issues: list[str] = []
    retained_bytes = 0
    ktx_files = 0
    for relative in GAMES106_ASSET_ALLOWLIST:
        path = root / relative
        if not path.is_file() or path.is_symlink():
            issues.append(f"missing retained GAMES106 asset: {relative}")
            continue
        retained_bytes += path.stat().st_size
        if relative.endswith(".ktx"):
            ktx_files += 1
            with path.open("rb") as handle:
                magic = handle.read(12)
            if magic not in {KTX1_MAGIC, KTX2_MAGIC}:
                issues.append(f"invalid KTX magic: {relative}")
        elif relative == "data/Roboto-Medium.ttf":
            with path.open("rb") as handle:
                magic = handle.read(4)
            if magic != b"\x00\x01\x00\x00":
                issues.append(f"invalid TrueType magic: {relative}")
    if retained_bytes != GAMES106_ASSET_TOTAL_BYTES:
        issues.append(
            "retained GAMES106 asset byte total mismatch: "
            f"expected {GAMES106_ASSET_TOTAL_BYTES}, actual {retained_bytes}"
        )
    if ktx_files != GAMES106_EXPECTED_KTX_FILES:
        issues.append(
            "retained GAMES106 KTX count mismatch: "
            f"expected {GAMES106_EXPECTED_KTX_FILES}, actual {ktx_files}"
        )

    external_uris = 0
    for relative in GAMES106_GLTF_ENTRYPOINTS:
        document = root / relative
        if not document.is_file() or document.is_symlink():
            issues.append(f"missing glTF entrypoint: {relative}")
            continue
        try:
            payload = json.loads(document.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            issues.append(f"invalid glTF JSON {relative}: {exc}")
            continue
        if not isinstance(payload, dict):
            issues.append(f"glTF root must be an object: {relative}")
            continue
        uri_records: list[object] = []
        for field in ("buffers", "images"):
            records = payload.get(field, [])
            if not isinstance(records, list):
                issues.append(f"glTF {field} must be a list: {relative}")
                continue
            uri_records.extend(records)
        for record in uri_records:
            if not isinstance(record, dict) or "uri" not in record:
                continue
            uri = record["uri"]
            if not isinstance(uri, str):
                issues.append(f"glTF URI must be a string: {relative}")
                continue
            if uri.startswith("data:"):
                continue
            external_uris += 1
            dependency, error = _safe_gltf_uri(root, document, uri)
            if error:
                issues.append(f"{relative}: {error}")
            elif dependency is None or not dependency.is_file() or dependency.is_symlink():
                issues.append(f"missing glTF URI dependency for {relative}: {uri}")
    if external_uris != GAMES106_EXPECTED_EXTERNAL_URIS:
        issues.append(
            "GAMES106 external glTF URI count mismatch: "
            f"expected {GAMES106_EXPECTED_EXTERNAL_URIS}, actual {external_uris}"
        )
    return issues


def audit(root: Path) -> dict:
    root = root.resolve()
    issues: list[str] = []
    free_bytes = shutil.disk_usage(root).free
    try:
        require_free_space(free_bytes)
    except RuntimeError as exc:
        issues.append(str(exc))

    primary_ledger_path = root / LEDGER_PATH
    ledger, ledger_issues = _load_ledger(primary_ledger_path)
    issues.extend(ledger_issues)
    supplemental, supplemental_issues = _load_supplemental_ledger(
        root / SUPPLEMENTAL_LEDGER_PATH
    )
    issues.extend(supplemental_issues)
    for relative in set(ledger) & set(supplemental):
        issues.append(f"duplicate primary/supplemental provenance entry: {relative}")
    primary_ledger = ledger
    ledger = {**primary_ledger, **supplemental}
    ledger_collected: str | None = None
    try:
        primary_payload = json.loads(primary_ledger_path.read_text(encoding="utf-8"))
        if isinstance(primary_payload, dict):
            value = primary_payload.get("collected")
            ledger_collected = value if isinstance(value, str) else None
    except (OSError, json.JSONDecodeError):
        pass
    record = root / RECORD_PATH
    issues.extend(_validate_record(record, primary_ledger, ledger_collected))
    sha_pattern = re.compile(r"^[0-9a-f]{64}$")
    commit_pattern = re.compile(r"^[0-9a-f]{40}$")
    raw_root = (root / "raw/games-courses").resolve()

    for relative in EXPECTED_PATHS:
        path = root / relative
        spec = SOURCE_SPECS[relative]
        entry = ledger.get(relative)
        if not path.exists():
            issues.append(f"missing expected source: {relative}")
            continue
        if entry is None:
            issues.append(f"missing provenance entry: {relative}")
            continue

        try:
            path.resolve().relative_to(raw_root)
        except ValueError:
            issues.append(f"source resolves outside raw/games-courses: {relative}")
            continue

        expected_kind = spec["kind"]
        if expected_kind == "file" and not path.is_file():
            issues.append(f"expected a file source: {relative}")
            continue
        if expected_kind == "directory" and not path.is_dir():
            issues.append(f"expected a directory source: {relative}")
            continue

        source = entry.get("source")
        expected_source = spec["source"]
        if not isinstance(source, str) or _canonical_url(source) != _canonical_url(
            expected_source
        ):
            issues.append(
                f"wrong source URL for {relative}: expected {expected_source}, got {source!r}"
            )

        collected = entry.get("collected")
        if not _valid_calendar_date(collected):
            issues.append(f"missing collection date for {relative}")
        published = entry.get("published")
        if not (
            isinstance(published, str)
            and published.strip()
            or isinstance(published, dict)
            and isinstance(published.get("reason"), str)
            and published["reason"].strip()
        ):
            issues.append(f"missing publication date or reason for {relative}")

        recorded_size = entry.get("size_bytes")
        actual_size = _source_size(path)
        if not isinstance(recorded_size, int) or recorded_size != actual_size:
            issues.append(
                f"size mismatch for {relative}: recorded {recorded_size!r}, actual {actual_size}"
            )

        recorded_hash = entry.get("sha256")
        if not isinstance(recorded_hash, str) or not sha_pattern.fullmatch(recorded_hash):
            issues.append(f"missing SHA-256 for {relative}")
        else:
            actual_hash = sha256_tree(path) if path.is_dir() else sha256_file(path)
            if recorded_hash != actual_hash:
                issues.append(
                    f"SHA-256 mismatch for {relative}: "
                    f"recorded {recorded_hash}, actual {actual_hash}"
                )

        additional_expected = set(spec.get("additional_sources", ()))
        additional_entries = entry.get("additional_sources", [])
        if not isinstance(additional_entries, list):
            issues.append(f"additional_sources must be a list for {relative}")
            additional_entries = []
        additional_actual = {
            component.get("source")
            for component in additional_entries
            if isinstance(component, dict) and isinstance(component.get("source"), str)
        }
        if additional_actual != additional_expected:
            issues.append(
                f"additional source set differs for {relative}: "
                f"expected {sorted(additional_expected)}, got {sorted(additional_actual)}"
            )
        for component in additional_entries:
            if not isinstance(component, dict):
                issues.append(f"invalid additional source record for {relative}")
                continue
            component_source = component.get("source", "")
            if component_source.endswith(".git"):
                if not commit_pattern.fullmatch(str(component.get("commit", ""))):
                    issues.append(
                        f"missing component commit for {relative}: {component_source}"
                    )
            elif not sha_pattern.fullmatch(str(component.get("sha256", ""))):
                issues.append(
                    f"missing component SHA-256 for {relative}: {component_source}"
                )
        issues.extend(_validate_pinned_identifiers(relative, entry, spec))

        validator = spec["validator"]
        required_members = spec.get("required_members", ())
        if validator == "repository":
            commit = entry.get("commit")
            if not isinstance(commit, str) or not commit_pattern.fullmatch(commit):
                issues.append(f"missing repository commit for {relative}")
            for member in required_members:
                if not (path / member).exists():
                    issues.append(f"{relative}: missing required repository member {member}")
            for nested in find_nested_git(path):
                issues.append(
                    f"nested Git metadata remains: {nested.relative_to(root).as_posix()}"
                )
            expected_file_count = spec.get("file_count")
            if expected_file_count is not None:
                actual_file_count = _source_file_count(path)
                if actual_file_count != expected_file_count:
                    issues.append(
                        f"file-count mismatch for {relative}: "
                        f"expected {expected_file_count}, actual {actual_file_count}"
                    )
            if relative == "raw/games-courses/assets/games106/repositories/games106":
                issues.extend(f"{relative}: {issue}" for issue in _validate_games106_assets(path))
        elif validator == "zip":
            issues.extend(
                f"{relative}: {issue}"
                for issue in validate_zip(path, required_members)
            )
        elif validator == "pdf":
            issues.extend(f"{relative}: {issue}" for issue in validate_pdf(path))
        elif validator == "unitypackage":
            issues.extend(
                f"{relative}: {issue}"
                for issue in validate_unitypackage(path, required_members)
            )
        elif validator == "tar.gz":
            issues.extend(
                f"{relative}: {issue}"
                for issue in validate_tar_gz(path, required_members)
            )

    unexpected = sorted(set(ledger) - set(EXPECTED_PATHS))
    for relative in unexpected:
        issues.append(f"unexpected provenance entry: {relative}")

    return {
        "checked_paths": sum((root / path).exists() for path in EXPECTED_PATHS),
        "expected_paths": len(EXPECTED_PATHS),
        "free_bytes": free_bytes,
        "issues": issues,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--audit",
        action="store_true",
        help="audit the immutable local source archive (the default operation)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    report = audit(args.root)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if report["issues"] else 0


if __name__ == "__main__":
    sys.exit(main())
