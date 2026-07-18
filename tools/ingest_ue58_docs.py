#!/usr/bin/env python3
"""Discover the bounded UE 5.8 networking documentation source set."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time
from typing import Callable, Literal, Mapping, Sequence
from urllib.parse import quote

import requests

from ue58_docs import (
    CurationRecord,
    CuratedCommand,
    CuratedSection,
    OfficialLink,
    build_manifest,
    canonicalize_epic_url,
    extract_page,
    extract_taxonomy,
    render_raw_record,
    slug_from_url,
)


FetchStatus = Literal["fetched", "cached", "unavailable"]
DiscoveryStatus = Literal["ingested", "excluded", "unavailable", "version_mismatch"]
ScopeReason = Literal["taxonomy", "required_prerequisite", "explicit_companion"]
_USER_AGENT = "ue58-dedicated-server-wiki-discovery/1.0 (+https://github.com/)"
_BACKOFF_SECONDS = (1, 2, 4)


@dataclass(frozen=True)
class FetchResult:
    requested_url: str
    final_url: str
    status: FetchStatus
    status_code: int | None
    html_text: str
    cache_path: Path | None
    content_sha256: str | None
    error: str


@dataclass(frozen=True)
class DiscoveryRow:
    canonical_url: str
    discovered_url: str
    title: str
    category: str
    scope_reason: ScopeReason
    companion_topic: str | None
    link_depth: int
    status: DiscoveryStatus
    status_reason: str
    ue_version: str | None
    version_evidence: str
    discovered_from: str
    wiki_consumers: tuple[str, ...]
    # Retained in memory only. It makes companion selection a strict one-hop
    # operation without putting raw page content in the generated report.
    outgoing_links: tuple[OfficialLink, ...] = ()
    companion_topics: tuple[str, ...] = ()
    companion_provenance: tuple[str, ...] = ()


@dataclass(frozen=True)
class DiscoveryReport:
    seed_url: str
    ue_version: str
    pages: tuple[DiscoveryRow, ...]
    category_counts: Mapping[str, int]
    status_counts: Mapping[str, int]
    missing_companion_topics: tuple[str, ...]


@dataclass(frozen=True)
class _CandidateInspection:
    canonical_url: str
    title: str
    status: DiscoveryStatus
    status_reason: str
    ue_version: str | None
    version_evidence: str


def _cache_paths(cache_dir: Path, canonical_url: str) -> tuple[Path, Path]:
    digest = sha256(canonical_url.encode("utf-8")).hexdigest()
    pages_dir = cache_dir / "pages"
    return pages_dir / f"{digest}.html", pages_dir / f"{digest}.json"


def _cached_result(requested_url: str, cache_dir: Path) -> FetchResult | None:
    page_path, metadata_path = _cache_paths(cache_dir, requested_url)
    if not page_path.is_file() or not metadata_path.is_file():
        return None
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        html_bytes = page_path.read_bytes()
        content_sha256 = sha256(html_bytes).hexdigest()
        status_code = metadata.get("status_code")
        if (
            not isinstance(status_code, int)
            or not 200 <= status_code < 300
            or metadata.get("content_sha256") != content_sha256
        ):
            return None
        final_url = canonicalize_epic_url(str(metadata["final_url"]))
        return FetchResult(
            requested_url, final_url, "cached", status_code, html_bytes.decode("utf-8"), page_path,
            content_sha256, ""
        )
    except (KeyError, OSError, UnicodeDecodeError, ValueError, json.JSONDecodeError):
        return None


def _cache_response(
    cache_dir: Path, canonical_url: str, response: requests.Response, html_bytes: bytes
) -> Path:
    final_url = canonicalize_epic_url(response.url)
    content_sha256 = sha256(html_bytes).hexdigest()
    metadata = {
        "requested_url": canonical_url,
        "final_url": final_url,
        "retrieved_at": datetime.now(UTC).isoformat(),
        "etag": response.headers.get("ETag", ""),
        "last_modified": response.headers.get("Last-Modified", ""),
        "status_code": response.status_code,
        "content_sha256": content_sha256,
    }
    cache_keys = tuple(dict.fromkeys((canonical_url, final_url)))
    cached_paths: list[Path] = []
    for cache_key in cache_keys:
        page_path, metadata_path = _cache_paths(cache_dir, cache_key)
        page_path.parent.mkdir(parents=True, exist_ok=True)
        page_path.write_bytes(html_bytes)
        metadata_path.write_text(
            json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8",
        )
        cached_paths.append(page_path)
    return cached_paths[0]


def fetch_page(
    session: requests.Session,
    url: str,
    cache_dir: Path,
    *,
    retries: int = 4,
    refresh: bool = False,
) -> FetchResult:
    """Fetch one official documentation page, with a content-addressable URL cache."""
    try:
        canonical_url = canonicalize_epic_url(url)
    except ValueError as error:
        return FetchResult(url, url, "unavailable", None, "", None, None, str(error))
    if not refresh:
        cached = _cached_result(canonical_url, cache_dir)
        if cached is not None:
            return cached

    attempts = max(1, min(retries, len(_BACKOFF_SECONDS) + 1))
    last_error = ""
    for attempt in range(attempts):
        try:
            response = session.get(
                canonical_url,
                headers={"User-Agent": _USER_AGENT, "Accept": "text/html"},
                timeout=(10, 45),
                allow_redirects=True,
            )
            status_code = response.status_code
            if status_code == 429 or 500 <= status_code <= 599:
                last_error = f"HTTP {status_code}"
                if attempt + 1 < attempts:
                    time.sleep(_BACKOFF_SECONDS[attempt])
                    continue
                return FetchResult(canonical_url, canonical_url, "unavailable", status_code, "", None, None, last_error)
            if status_code < 200 or status_code >= 300:
                return FetchResult(canonical_url, canonical_url, "unavailable", status_code, "", None, None, f"HTTP {status_code}")
            try:
                redirect_urls = tuple(hop.url for hop in (getattr(response, "history", ()) or ())) + (response.url,)
                for redirect_url in redirect_urls:
                    canonicalize_epic_url(redirect_url)
                final_url = canonicalize_epic_url(response.url)
            except ValueError:
                return FetchResult(canonical_url, response.url, "unavailable", status_code, "", None, None, "redirected outside official Epic documentation")
            content_type = response.headers.get("Content-Type", "").casefold()
            if not content_type.startswith("text/html"):
                return FetchResult(canonical_url, final_url, "unavailable", status_code, "", None, None, f"non-HTML content type: {content_type or 'missing'}")
            html_bytes = getattr(response, "content", response.text.encode("utf-8"))
            cache_path = _cache_response(cache_dir, canonical_url, response, html_bytes)
            return FetchResult(
                canonical_url, final_url, "fetched", status_code,
                html_bytes.decode(getattr(response, "encoding", None) or "utf-8"),
                cache_path, sha256(html_bytes).hexdigest(), ""
            )
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as error:
            last_error = f"{type(error).__name__}: {error}"
            if attempt + 1 < attempts:
                time.sleep(_BACKOFF_SECONDS[attempt])
                continue
    return FetchResult(canonical_url, canonical_url, "unavailable", None, "", None, None, last_error)


def _taxonomy_counts(pages: tuple[DiscoveryRow, ...], categories: tuple[str, ...]) -> dict[str, int]:
    return {
        category: sum(
            row.category == category and row.scope_reason == "taxonomy" for row in pages
        )
        for category in categories
    }


def _report(
    seed_url: str, ue_version: str, pages: tuple[DiscoveryRow, ...], categories: tuple[str, ...], missing: tuple[str, ...] = ()
) -> DiscoveryReport:
    return DiscoveryReport(
        seed_url=seed_url,
        ue_version=ue_version,
        pages=pages,
        category_counts=_taxonomy_counts(pages, categories),
        status_counts=dict(sorted(Counter(row.status for row in pages).items())),
        missing_companion_topics=missing,
    )


def _excluded_reason(url: str, scope: dict[str, object]) -> str | None:
    path = canonicalize_epic_url(url)
    for fragment in scope["excluded_path_fragments"]:
        if str(fragment) in path:
            return f"excluded by scope fragment: {fragment}"
    return None


def discover_scope_from_fetcher(
    scope: dict[str, object], fetcher: Callable[[str], FetchResult]
) -> DiscoveryReport:
    """Discover and validate taxonomy pages using an injected fetch boundary."""
    seed_url = canonicalize_epic_url(str(scope["seed_url"]))
    ue_version = str(scope["ue_version"])
    categories = tuple(str(category) for category in scope["required_categories"])
    seed = fetcher(seed_url)
    if seed.status == "unavailable":
        return _report(seed_url, ue_version, (), categories)
    taxonomy = extract_taxonomy(seed.html_text, seed.final_url, categories)
    rows: list[DiscoveryRow] = []
    for category in categories:
        for canonical_url in taxonomy[category]:
            excluded_reason = _excluded_reason(canonical_url, scope)
            fetched = fetcher(canonical_url)
            if fetched.status == "unavailable":
                rows.append(DiscoveryRow(
                    canonical_url, canonical_url, "", category, "taxonomy", None, 0, "unavailable",
                    "; ".join(filter(None, (excluded_reason, fetched.error or "page unavailable"))), None, "", seed_url,
                    tuple(scope["article_routes"][category]),
                ))
                continue
            page = extract_page(fetched.html_text, fetched.final_url)
            if excluded_reason:
                status = "excluded"
                reason = excluded_reason
            elif page.ue_version != ue_version:
                status: DiscoveryStatus = "version_mismatch"
                reason = f"UE {ue_version} version evidence was not found"
            else:
                status = "ingested"
                reason = "UE 5.8 version evidence verified"
            rows.append(DiscoveryRow(
                page.canonical_url, canonical_url, page.title, category, "taxonomy", None, 0,
                status, reason, page.ue_version, page.version_evidence, seed_url,
                tuple(scope["article_routes"][category]), page.official_links,
            ))
    return _report(seed_url, ue_version, tuple(rows), categories)


def discover_scope(scope: dict[str, object], cache_dir: Path, *, refresh: bool = False) -> DiscoveryReport:
    """Discover taxonomy pages through the production HTTP/cache boundary."""
    with requests.Session() as session:
        fetcher = lambda url: fetch_page(session, url, cache_dir, refresh=refresh)
        taxonomy_report = discover_scope_from_fetcher(
            scope,
            fetcher,
        )
        return select_companions(taxonomy_report, scope, fetcher)


def _normalise_topic(value: str) -> str:
    return " ".join(value.casefold().replace("eos", "epic online services").split())


def _covers_topic(topic: str, link: OfficialLink, target_title: str) -> bool:
    topic_text = _normalise_topic(topic)
    haystack = _normalise_topic(f"{link.text} {target_title}")
    if topic_text in haystack:
        return True
    topic_terms = {term for term in topic_text.split() if term not in {"and", "for", "the", "with"}}
    return bool(topic_terms) and topic_terms.issubset(set(haystack.split()))


def _is_dedicated_or_lyra(row: DiscoveryRow) -> bool:
    text = f"{row.canonical_url} {row.title}".casefold()
    return "dedicated-server" in text or "lyra" in text or "epic-online-services" in text


def _configured_decision(
    payload: object, required_topics: set[str], label: str,
) -> tuple[str, str, str, tuple[str, ...]] | None:
    if not isinstance(payload, dict):
        raise ValueError(f"{label} entries must be objects")
    topic = str(payload.get("topic", "")).strip()
    if topic not in required_topics:
        return None
    canonical_url = canonicalize_epic_url(str(payload.get("canonical_url", "")))
    rationale = str(payload.get("rationale", "")).strip()
    consumers = tuple(str(value) for value in payload.get("wiki_consumers", ()))
    if not rationale or not consumers or any(
        not route.startswith("wiki/") or not route.endswith(".md") for route in consumers
    ):
        raise ValueError(f"{label} entries require an exact rationale and wiki consumers")
    return topic, canonical_url, rationale, consumers


def _required_topic_consumer_routes(
    scope: Mapping[str, object], topics: Sequence[str],
) -> dict[str, tuple[str, ...]]:
    payload = scope.get("required_topic_consumers", {})
    if not isinstance(payload, dict):
        raise ValueError("required_topic_consumers must be an object")
    configured: dict[str, tuple[str, ...]] = {}
    for topic, values in payload.items():
        if topic not in topics:
            continue
        if not isinstance(values, list) or not values:
            raise ValueError("required_topic_consumers entries must be non-empty lists")
        routes = tuple(str(value) for value in values)
        if len(routes) != len(set(routes)) or any(
            not route.startswith("wiki/") or not route.endswith(".md") for route in routes
        ):
            raise ValueError("required_topic_consumers entries must contain unique wiki routes")
        configured[str(topic)] = routes
    return configured


def _consumers_for_topics(
    topics: Sequence[str], inherited: Sequence[str],
    configured: Mapping[str, tuple[str, ...]],
) -> tuple[str, ...]:
    if not any(topic in configured for topic in topics):
        return tuple(inherited)
    routes: list[str] = []
    for topic in topics:
        routes.extend(configured.get(topic, tuple(inherited)))
    return tuple(dict.fromkeys(routes))


def _annotate_required_topics(
    report: DiscoveryReport, scope: dict[str, object], topic_masks: Mapping[str, int],
) -> tuple[DiscoveryReport, int, int]:
    pages = list(report.pages)
    validated_mask = 0
    candidate_mask = 0
    seen_topics: set[str] = set()
    required_topics = set(topic_masks)
    for payload in scope.get("required_topic_annotations", ()):
        decision = _configured_decision(payload, required_topics, "required_topic_annotations")
        if decision is None:
            continue
        topic, canonical_url, rationale, consumers = decision
        if topic in seen_topics:
            raise ValueError(f"required topic annotation is duplicated: {topic}")
        seen_topics.add(topic)
        matches = [index for index, row in enumerate(pages) if row.canonical_url == canonical_url]
        if len(matches) != 1:
            raise ValueError(
                f"required topic annotation must name exactly one discovered page: {canonical_url}"
            )
        index = matches[0]
        row = pages[index]
        pages[index] = replace(
            row,
            companion_topic=row.companion_topic or topic,
            status_reason=f"{row.status_reason}; required topic rationale: {rationale}",
            wiki_consumers=tuple(dict.fromkeys((*row.wiki_consumers, *consumers))),
            companion_topics=tuple(dict.fromkeys((*row.companion_topics, topic))),
            companion_provenance=tuple(dict.fromkeys((*row.companion_provenance, canonical_url))),
        )
        candidate_mask |= topic_masks[topic]
        if row.status == "ingested":
            validated_mask |= topic_masks[topic]
    return (
        _report(
            report.seed_url,
            report.ue_version,
            tuple(pages),
            tuple(str(category) for category in scope["required_categories"]),
            report.missing_companion_topics,
        ),
        validated_mask,
        candidate_mask,
    )


def _explicit_companion_rows(
    report: DiscoveryReport,
    scope: dict[str, object],
    fetcher: Callable[[str], FetchResult] | None,
    topic_masks: Mapping[str, int],
) -> tuple[tuple[DiscoveryRow, ...], int, int]:
    required_topics = set(topic_masks)
    known_pages = {row.canonical_url: row for row in report.pages if row.status == "ingested"}
    occupied_urls = {row.canonical_url for row in report.pages}
    seen_topics: set[str] = set()
    seen_urls: set[str] = set()
    rows: list[DiscoveryRow] = []
    validated_mask = 0
    candidate_mask = 0
    for payload in scope.get("explicit_companions", ()):
        decision = _configured_decision(payload, required_topics, "explicit_companions")
        if decision is None:
            continue
        topic, canonical_url, rationale, consumers = decision
        if topic in seen_topics:
            raise ValueError(f"explicit companion topic is duplicated: {topic}")
        if canonical_url in occupied_urls or canonical_url in seen_urls:
            raise ValueError(f"explicit companion URL is not unique: {canonical_url}")
        seen_topics.add(topic)
        seen_urls.add(canonical_url)
        inspection = _inspect_candidate(canonical_url, report, fetcher, known_pages)
        rows.append(DiscoveryRow(
            inspection.canonical_url,
            canonical_url,
            inspection.title,
            "",
            "explicit_companion",
            topic,
            0,
            inspection.status,
            f"{inspection.status_reason}; explicit companion rationale: {rationale}",
            inspection.ue_version,
            inspection.version_evidence,
            report.seed_url,
            consumers,
            companion_topics=(topic,),
            companion_provenance=(report.seed_url,),
        ))
        candidate_mask |= topic_masks[topic]
        if inspection.status == "ingested":
            validated_mask |= topic_masks[topic]
    return tuple(rows), validated_mask, candidate_mask


def _inspect_candidate(
    url: str,
    report: DiscoveryReport,
    fetcher: Callable[[str], FetchResult] | None,
    known_pages: Mapping[str, DiscoveryRow],
) -> _CandidateInspection:
    if fetcher is None:
        known = known_pages.get(url)
        if known is not None and known.status == "ingested":
            return _CandidateInspection(
                known.canonical_url, known.title, "ingested", known.status_reason,
                known.ue_version, known.version_evidence,
            )
        return _CandidateInspection(url, "", "unavailable", "candidate target was not fetched", None, "")
    fetched = fetcher(url)
    if fetched.status == "unavailable":
        return _CandidateInspection(
            url, "", "unavailable", fetched.error or "page unavailable", None, ""
        )
    page = extract_page(fetched.html_text, fetched.final_url)
    if page.ue_version != report.ue_version:
        return _CandidateInspection(
            page.canonical_url, page.title, "version_mismatch",
            f"UE {report.ue_version} version evidence was not found", page.ue_version,
            page.version_evidence,
        )
    return _CandidateInspection(
        page.canonical_url, page.title, "ingested", "UE 5.8 version evidence verified",
        page.ue_version, page.version_evidence,
    )


def select_companions(
    report: DiscoveryReport,
    scope: dict[str, object],
    fetcher: Callable[[str], FetchResult] | None = None,
) -> DiscoveryReport:
    """Choose a deterministic, one-hop set of required companion references."""
    categories = tuple(str(category) for category in scope["required_categories"])
    topics = tuple(str(topic) for topic in scope["required_companion_topics"])
    topic_masks = {topic: 1 << index for index, topic in enumerate(topics)}
    topic_consumers = _required_topic_consumer_routes(scope, topics)
    report, annotated_mask, configured_candidate_mask = _annotate_required_topics(
        report, scope, topic_masks
    )
    explicit_urls = {
        decision[1]
        for payload in scope.get("explicit_companions", ())
        if (decision := _configured_decision(
            payload, set(topic_masks), "explicit_companions"
        )) is not None
    }
    accepted = tuple(row for row in report.pages if row.status == "ingested")
    known_pages = {row.canonical_url: row for row in accepted}
    raw_links = [
        (source, link) for source in accepted for link in source.outgoing_links
        if link.url not in explicit_urls
    ]
    inspections: dict[str, _CandidateInspection] = {}
    for _, link in raw_links:
        if link.url not in inspections:
            inspections[link.url] = _inspect_candidate(link.url, report, fetcher, known_pages)

    aggregates: dict[str, list[object]] = {}
    for source, link in raw_links:
        inspection = inspections[link.url]
        covered = tuple(
            topic for topic in topics if _covers_topic(topic, link, inspection.title)
        )
        if not covered:
            continue
        aggregates.setdefault(inspection.canonical_url, [inspection, []])[1].append((source, link, covered))

    candidate_rows = []
    for canonical_url, (inspection, occurrences) in aggregates.items():
        all_covered = tuple(
            topic for topic in topics if any(topic in occurrence[2] for occurrence in occurrences)
        )
        best_source, best_link, _ = min(
            occurrences,
            key=lambda occurrence: (
                0 if any(
                    _normalise_topic(topic) in _normalise_topic(
                        f"{occurrence[1].text} {inspection.title}"
                    )
                    for topic in occurrence[2]
                ) else 1,
                0 if _is_dedicated_or_lyra(occurrence[0]) else 1,
                occurrence[0].canonical_url,
            ),
        )
        rank = (
            0 if any(
                _normalise_topic(topic) in _normalise_topic(
                    f"{best_link.text} {inspection.title}"
                ) for topic in all_covered
            ) else 1,
            0 if _is_dedicated_or_lyra(best_source) else 1,
            0 if inspection.ue_version == report.ue_version else 1,
            len(canonical_url),
            canonical_url,
        )
        provenance = (best_source.canonical_url,) + tuple(sorted({
            source.canonical_url for source, _, _ in occurrences
        } - {best_source.canonical_url}))
        mask = sum(topic_masks[topic] for topic in all_covered)
        candidate_rows.append((rank, best_source, best_link, all_covered, inspection, provenance, mask))
    candidate_rows.sort(key=lambda candidate: candidate[0])

    # The scope has only nine companion topics, so a bitmask dynamic program
    # provides an exact minimum set cover without extending discovery past one hop.
    candidate_mask = 0
    valid_rows = []
    for candidate in candidate_rows:
        candidate_mask |= candidate[-1]
        if candidate[4].status == "ingested":
            valid_rows.append(candidate)
    target_mask = 0
    for candidate in valid_rows:
        target_mask |= candidate[-1]
    states: dict[int, tuple[int, ...]] = {0: ()}
    for index, candidate in enumerate(valid_rows):
        for covered_mask, selected_indexes in tuple(states.items()):
            new_mask = covered_mask | candidate[-1]
            if new_mask == covered_mask:
                continue
            proposal = selected_indexes + (index,)
            current = states.get(new_mask)
            proposal_key = (len(proposal), tuple(valid_rows[item][0] for item in proposal))
            if current is None or proposal_key < (
                len(current), tuple(valid_rows[item][0] for item in current)
            ):
                states[new_mask] = proposal

    selected_indexes = states.get(target_mask, ())
    validated_mask = 0
    selected: list[DiscoveryRow] = []
    for index in selected_indexes:
        _, source, link, covered, inspection, provenance, mask = valid_rows[index]
        validated_mask |= mask
        selected.append(DiscoveryRow(
            inspection.canonical_url, link.url, inspection.title, source.category,
            "required_prerequisite", covered[0], 1, inspection.status, inspection.status_reason,
            inspection.ue_version, inspection.version_evidence,
            source.canonical_url,
            _consumers_for_topics(covered, source.wiki_consumers, topic_consumers),
            companion_topics=covered,
            companion_provenance=provenance,
        ))

    for _, source, link, covered, inspection, provenance, mask in candidate_rows:
        if inspection.status == "ingested" or not mask & ~target_mask:
            continue
        selected.append(DiscoveryRow(
            inspection.canonical_url, link.url, inspection.title, source.category,
            "required_prerequisite", covered[0], 1, inspection.status,
            f"{inspection.status_reason}; required topics: {', '.join(covered)}",
            inspection.ue_version, inspection.version_evidence, source.canonical_url,
            _consumers_for_topics(covered, source.wiki_consumers, topic_consumers),
            companion_topics=covered, companion_provenance=provenance,
        ))

    explicit_rows, explicit_mask, explicit_candidate_mask = _explicit_companion_rows(
        report, scope, fetcher, topic_masks
    )
    selected.extend(explicit_rows)
    validated_mask |= annotated_mask | explicit_mask
    candidate_mask |= configured_candidate_mask | explicit_candidate_mask

    missing = tuple(topic for topic in topics if not validated_mask & topic_masks[topic])
    for topic in topics:
        if candidate_mask & topic_masks[topic]:
            continue
        synthetic_url = (
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/"
            f"missing-companion-{quote(topic.casefold().replace(' ', '-'), safe='-')}"
        )
        selected.append(DiscoveryRow(
            synthetic_url, synthetic_url, "", "", "required_prerequisite", topic, 1,
            "unavailable", f"missing required companion topic: {topic}", None, "", report.seed_url,
            _consumers_for_topics((topic,), (), topic_consumers),
            companion_topics=(topic,), companion_provenance=(),
        ))
    pages = report.pages + tuple(selected)
    canonical_urls = tuple(row.canonical_url for row in pages)
    if len(canonical_urls) != len(set(canonical_urls)):
        raise ValueError("discovery report contains duplicate canonical URLs")
    return _report(report.seed_url, report.ue_version, pages, categories, missing)


def report_as_json(report: DiscoveryReport) -> dict[str, object]:
    return {
        "schema_version": 1,
        "seed_url": report.seed_url,
        "ue_version": report.ue_version,
        "generated_at": datetime.now(UTC).isoformat(),
        "category_counts": dict(report.category_counts),
        "status_counts": dict(report.status_counts),
        "missing_companion_topics": list(report.missing_companion_topics),
        "pages": [
            {key: value for key, value in asdict(row).items() if key != "outgoing_links"}
            for row in report.pages
        ],
    }


def _load_scope(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_curation(path: Path) -> CurationRecord:
    """Load the deliberately small, reviewable curation JSON schema."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    expected = {
        "canonical_url", "technical_sections", "commands", "constraints", "related_official_urls",
    }
    if set(payload) != expected:
        raise ValueError(f"{path}: curation JSON must contain exactly {sorted(expected)}")
    try:
        return CurationRecord(
            canonical_url=str(payload["canonical_url"]),
            technical_sections=tuple(CuratedSection(
                source_heading=str(section["source_heading"]),
                notes=tuple(str(note) for note in section["notes"]),
            ) for section in payload["technical_sections"]),
            commands=tuple(CuratedCommand(
                label=str(command["label"]), language=str(command["language"]), text=str(command["text"]),
            ) for command in payload["commands"]),
            constraints=tuple(str(value) for value in payload["constraints"]),
            related_official_urls=tuple(str(value) for value in payload["related_official_urls"]),
        )
    except (KeyError, TypeError) as error:
        raise ValueError(f"{path}: invalid curation record") from error


def _row_from_json(payload: Mapping[str, object]) -> DiscoveryRow:
    return DiscoveryRow(
        canonical_url=str(payload["canonical_url"]), discovered_url=str(payload["discovered_url"]),
        title=str(payload["title"]), category=str(payload["category"]),
        scope_reason=str(payload["scope_reason"]), companion_topic=payload.get("companion_topic") or None,
        link_depth=int(payload["link_depth"]), status=str(payload["status"]),
        status_reason=str(payload["status_reason"]), ue_version=payload.get("ue_version") or None,
        version_evidence=str(payload["version_evidence"]), discovered_from=str(payload["discovered_from"]),
        wiki_consumers=tuple(str(value) for value in payload.get("wiki_consumers", ())),
        companion_topics=tuple(str(value) for value in payload.get("companion_topics", ())),
        companion_provenance=tuple(str(value) for value in payload.get("companion_provenance", ())),
    )


def _load_report_rows(report_path: Path) -> tuple[DiscoveryRow, ...]:
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    pages = payload.get("pages")
    if not isinstance(pages, list):
        raise ValueError(f"{report_path}: discovery report has no pages list")
    return tuple(_row_from_json(page) for page in pages if isinstance(page, dict))


def _generated_files(generated_dir: Path) -> tuple[Path, ...]:
    if not generated_dir.is_dir():
        raise ValueError(f"generated raw tree does not exist: {generated_dir}")
    raw_root = generated_dir / "raw" / "unreal-engine" / "ue58-dedicated-server"
    manifest = generated_dir / "source-manifest.json"
    if not raw_root.is_dir() or not manifest.is_file():
        raise ValueError("generated raw tree must contain raw/unreal-engine/ue58-dedicated-server and source-manifest.json")
    files = tuple(sorted(path for path in generated_dir.rglob("*") if path.is_file()))
    allowed = {manifest, *raw_root.glob("*.md")}
    if not files or any(path.is_symlink() or path not in allowed for path in files):
        raise ValueError("generated raw tree contains an unexpected or unsafe file")
    try:
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        records = payload["records"]
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as error:
        raise ValueError("generated source manifest is malformed") from error
    if not isinstance(records, list):
        raise ValueError("generated source manifest records must be a list")
    expected: dict[str, str] = {}
    prefix = "raw/unreal-engine/ue58-dedicated-server/"
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("status"), str):
            raise ValueError("generated source manifest record is malformed")
        raw_path = record.get("raw_path")
        raw_sha256 = record.get("raw_sha256")
        if record["status"] != "ingested":
            if any(
                field in record for field in ("raw_path", "raw_sha256", "content_sha256")
            ):
                raise ValueError("non-ingested manifest record must not contain source fields")
            continue
        if (
            not isinstance(raw_path, str) or not raw_path.startswith(prefix) or "/../" in raw_path
            or not raw_path.endswith(".md") or not isinstance(raw_sha256, str)
            or not re.fullmatch(r"[0-9a-f]{64}", raw_sha256)
        ):
            raise ValueError("ingested manifest record has invalid raw_path or raw_sha256")
        if raw_path in expected:
            raise ValueError("generated source manifest repeats a raw_path")
        expected[raw_path] = raw_sha256
    actual = {path.relative_to(generated_dir).as_posix(): path for path in raw_root.glob("*.md")}
    if set(actual) != set(expected):
        raise ValueError("generated raw Markdown files do not exactly match the source manifest")
    for raw_path, expected_hash in expected.items():
        actual_hash = sha256(actual[raw_path].read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            raise ValueError(f"generated raw record raw_sha256 mismatch: {raw_path}")
    return files


def install_raw_tree(generated_dir: Path, repository_root: Path) -> tuple[Path, ...]:
    """Install a complete generated tree only when every destination is absent."""
    files = _generated_files(generated_dir)
    generated_manifest = generated_dir / "source-manifest.json"
    installed_manifest = Path(
        "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
    )
    destinations = tuple(
        repository_root / (
            installed_manifest
            if source == generated_manifest
            else source.relative_to(generated_dir)
        )
        for source in files
    )
    existing = tuple(destination for destination in destinations if destination.exists() or destination.is_symlink())
    if existing:
        raise FileExistsError(f"refusing to overwrite existing raw record: {existing[0]}")
    for destination in destinations:
        destination.parent.mkdir(parents=True, exist_ok=True)
    installed: list[Path] = []
    try:
        for source, destination in zip(files, destinations, strict=True):
            descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            with os.fdopen(descriptor, "wb") as target:
                target.write(source.read_bytes())
            installed.append(destination)
    except Exception:
        for destination in installed:
            destination.unlink(missing_ok=True)
        raise
    return destinations


def render_raw_tree(
    scope: Mapping[str, object], cache_dir: Path, report_path: Path, curation_dir: Path,
    output_dir: Path, collected: str,
) -> tuple[Path, ...]:
    """Render only accepted cached pages into an installable, immutable tree."""
    if output_dir.exists():
        raise FileExistsError(f"refusing to overwrite generated output: {output_dir}")
    rows = _load_report_rows(report_path)
    raw_records: dict[str, str] = {}
    pages: dict[str, tuple[object, CurationRecord | None]] = {}
    for row in rows:
        if row.status == "unavailable":
            continue
        cached = _cached_result(row.canonical_url, cache_dir)
        if cached is None:
            raise FileNotFoundError(f"missing valid cached page for {row.canonical_url}")
        page = extract_page(cached.html_text, cached.final_url)
        if row.status == "ingested" and (
            page.canonical_url != row.canonical_url
            or page.ue_version != str(scope["ue_version"])
            or row.ue_version != str(scope["ue_version"])
        ):
            raise ValueError(f"ingested cached page no longer matches UE {scope['ue_version']} discovery evidence: {row.canonical_url}")
        if row.status != "ingested":
            pages[row.canonical_url] = (page, None)
            continue
        curation = _load_curation(curation_dir / f"{slug_from_url(row.canonical_url)}.json")
        raw_records[row.canonical_url] = render_raw_record(row, page, curation, collected)
        pages[row.canonical_url] = (page, curation)
    manifest = build_manifest(rows, raw_records, collected, tuple(str(category) for category in scope["required_categories"]))
    manifest["seed_url"] = str(scope["seed_url"])
    manifest["required_categories"] = list(scope["required_categories"])
    for record in manifest["records"]:
        assert isinstance(record, dict)
        page_curation = pages.get(record["canonical_url"])
        if record["status"] == "ingested" and page_curation is not None:
            page, curation = page_curation
            record["published"] = page.published or "Unknown"
            record["content_sha256"] = page.content_sha256
            record["feature_labels"] = list(page.feature_labels)
            record["related_official_urls"] = list(curation.related_official_urls) if curation else []
    raw_root = output_dir / "raw" / "unreal-engine" / "ue58-dedicated-server"
    raw_root.mkdir(parents=True)
    files: list[Path] = []
    for url, raw in raw_records.items():
        path = raw_root / f"{slug_from_url(url)}.md"
        path.write_text(raw, encoding="utf-8")
        files.append(path)
    manifest_path = output_dir / "source-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return tuple(files + [manifest_path])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    discover = subparsers.add_parser("discover", help="discover the scoped UE documentation set")
    discover.add_argument("--scope", type=Path, required=True)
    discover.add_argument("--cache-dir", type=Path, required=True)
    discover.add_argument("--report", type=Path, required=True)
    discover.add_argument("--refresh", action="store_true")
    render = subparsers.add_parser("render", help="render reviewed cached pages into a raw source tree")
    render.add_argument("--scope", type=Path, required=True)
    render.add_argument("--cache-dir", type=Path, required=True)
    render.add_argument("--report", type=Path, required=True)
    render.add_argument("--curation-dir", type=Path, required=True)
    render.add_argument("--output", type=Path, required=True)
    render.add_argument("--collected", default="2026-07-17")
    install = subparsers.add_parser("install", help="install a generated raw tree without overwriting files")
    install.add_argument("--generated", type=Path, required=True)
    install.add_argument("--repository-root", "--root", dest="repository_root", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "render":
        render_raw_tree(_load_scope(args.scope), args.cache_dir, args.report, args.curation_dir, args.output, args.collected)
        return 0
    if args.command == "install":
        try:
            install_raw_tree(args.generated, args.repository_root)
        except FileExistsError as error:
            print(error, file=sys.stderr)
            return 2
        return 0
    scope = _load_scope(args.scope)
    report = discover_scope(scope, args.cache_dir, refresh=args.refresh)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report_as_json(report), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    categories = tuple(str(category) for category in scope["required_categories"])
    return 0 if all(report.category_counts.get(category, 0) >= 1 for category in categories) else 2


if __name__ == "__main__":
    raise SystemExit(main())
