"""Dependency-free extraction helpers for the UE 5.8 documentation pipeline."""

from dataclasses import dataclass
from hashlib import sha256
from html.parser import HTMLParser
import json
import re
from typing import Iterable
from urllib.parse import quote, unquote, urljoin, urlsplit, urlunsplit


_DOCUMENTATION_PREFIX = "/documentation/en-us/unreal-engine/"
_LEGACY_DOCUMENTATION_PREFIX = "/documentation/unreal-engine/"
_HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
_BLOCKED_TAGS = frozenset({"nav", "footer", "button"})
_NON_RENDERED_TAGS = frozenset({"script", "style", "template"})
_FEATURE_LABELS = {
    "experimental": "Experimental",
    "beta": "Beta",
    "deprecated": "Deprecated",
    "use caution when shipping": "Use caution when shipping",
}


@dataclass(frozen=True)
class OfficialLink:
    text: str
    url: str


@dataclass(frozen=True)
class ExtractedPage:
    requested_url: str
    canonical_url: str
    title: str
    ue_version: str | None
    version_evidence: str
    published: str
    headings: tuple[str, ...]
    paragraphs: tuple[str, ...]
    code_blocks: tuple[str, ...]
    official_links: tuple[OfficialLink, ...]
    feature_labels: tuple[str, ...]
    content_sha256: str


def canonicalize_epic_url(url: str) -> str:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc.casefold() != "dev.epicgames.com":
        raise ValueError(f"not an official Epic HTTPS URL: {url}")
    path = re.sub(r"/+", "/", unquote(parsed.path)).rstrip("/")
    if any(segment in {".", ".."} for segment in path.split("/")):
        raise ValueError(f"dot segments are not allowed in documentation URLs: {url}")
    if path.startswith(_LEGACY_DOCUMENTATION_PREFIX):
        path = path.replace(
            _LEGACY_DOCUMENTATION_PREFIX,
            _DOCUMENTATION_PREFIX,
            1,
        )
    if not path.startswith(_DOCUMENTATION_PREFIX):
        raise ValueError(f"outside Unreal Engine documentation: {url}")
    return urlunsplit(("https", "dev.epicgames.com", quote(path, safe="/-"), "", ""))


def slug_from_url(url: str) -> str:
    """Return the constrained, final article slug for an Epic documentation URL."""
    slug = urlsplit(canonicalize_epic_url(url)).path.rsplit("/", 1)[-1]
    if not slug or len(slug) > 100 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError(f"invalid documentation slug: {slug or url}")
    return slug


def _normalise(text: str) -> str:
    return " ".join(text.split())


class _DocumentParser(HTMLParser):
    """Collect the small, stable subset of document structure used by ingestion."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._stack: list[str] = []
        self._main_depth: int | None = None
        self._blocked_depth = 0
        self._non_rendered_depth = 0
        self._collectors: list[tuple[str, list[str]]] = []
        self._anchors: list[tuple[str | None, list[str]]] = []
        self._version_collectors: list[tuple[int, list[str]]] = []
        self._in_title = False
        self._title_parts: list[str] = []
        self.title = ""
        self.headings: list[str] = []
        self.paragraphs: list[str] = []
        self.code_blocks: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.content: list[tuple[str, str]] = []
        self.visible_text: list[str] = []
        self.version_selector_values: list[str] = []
        self.metadata_versions: list[str] = []
        self.published = ""
        self._json_ld_parts: list[str] | None = None

    @property
    def in_main(self) -> bool:
        return (
            self._main_depth is not None
            and self._blocked_depth == 0
            and self._non_rendered_depth == 0
        )

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.casefold()
        attrs_map = {key.casefold(): value or "" for key, value in attrs}
        self._stack.append(tag)
        if tag == "title":
            self._in_title = True
            self._title_parts = []
        if tag == "main" and self._main_depth is None:
            self._main_depth = len(self._stack)
        if self._main_depth is not None and tag in _BLOCKED_TAGS:
            self._blocked_depth += 1
        if self._main_depth is not None and tag in _NON_RENDERED_TAGS:
            self._non_rendered_depth += 1

        self._capture_metadata(tag, attrs_map)
        if tag == "script" and attrs_map.get("type", "").casefold() == "application/ld+json":
            self._json_ld_parts = []

        self._begin_version_collector(tag, attrs_map)
        if not self.in_main:
            return

        if tag in _HEADING_TAGS:
            self._collectors.append(("heading", []))
        elif tag == "p":
            self._collectors.append(("paragraph", []))
        elif tag == "pre":
            self._collectors.append(("code", []))
        elif tag == "code" and "pre" not in self._stack[:-1]:
            self._collectors.append(("code", []))
        if tag == "a":
            self._anchors.append((attrs_map.get("href"), []))

    def handle_endtag(self, tag: str) -> None:
        tag = tag.casefold()
        was_in_main = self.in_main
        if was_in_main:
            if tag == "a" and self._anchors:
                href, parts = self._anchors.pop()
                text = _normalise("".join(parts))
                if href:
                    self.links.append((text, href))
            collector_kind = {**{heading: "heading" for heading in _HEADING_TAGS}, "p": "paragraph", "pre": "code", "code": "code"}.get(tag)
            if tag == "code" and "pre" in self._stack[:-1]:
                collector_kind = None
            if collector_kind and self._collectors and self._collectors[-1][0] == collector_kind:
                kind, parts = self._collectors.pop()
                text = _normalise("".join(parts))
                if text:
                    if kind == "heading":
                        self.headings.append(text)
                    elif kind == "paragraph":
                        self.paragraphs.append(text)
                    else:
                        self.code_blocks.append(text)
                    self.content.append((kind, text))

        if tag == "title":
            self.title = _normalise("".join(self._title_parts))
            self._in_title = False
        if tag == "script" and self._json_ld_parts is not None:
            self._capture_json_ld("".join(self._json_ld_parts))
            self._json_ld_parts = None

        if self._main_depth is not None and tag in _BLOCKED_TAGS and self._blocked_depth:
            self._blocked_depth -= 1
        if self._main_depth is not None and tag in _NON_RENDERED_TAGS and self._non_rendered_depth:
            self._non_rendered_depth -= 1
        if tag == "main" and self._main_depth == len(self._stack):
            self._main_depth = None
        self._finish_version_collector(len(self._stack))
        if self._stack:
            self._stack.pop()

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_parts.append(data)
        if self._json_ld_parts is not None:
            self._json_ld_parts.append(data)
        if self.in_main:
            for _, parts in self._collectors:
                parts.append(data)
            for _, parts in self._anchors:
                parts.append(data)
            self.visible_text.append(data)
        if self._non_rendered_depth == 0:
            for _, parts in self._version_collectors:
                parts.append(data)

    def _begin_version_collector(self, tag: str, attrs: dict[str, str]) -> None:
        attributes = " ".join(
            value for key, value in attrs.items() if key in {"class", "id", "data-testid", "aria-label"}
        ).casefold()
        if "version" in attributes:
            self._version_collectors.append((len(self._stack), []))

    def _finish_version_collector(self, closing_depth: int) -> None:
        if not self._version_collectors:
            return
        opening_depth, parts = self._version_collectors[-1]
        if closing_depth == opening_depth:
            self._version_collectors.pop()
            value = _normalise("".join(parts))
            if value:
                self.version_selector_values.append(value)

    def _capture_metadata(self, tag: str, attrs: dict[str, str]) -> None:
        if tag == "meta":
            label = " ".join(attrs.get(key, "") for key in ("name", "property", "itemprop")).casefold()
            value = attrs.get("content", "").strip()
            if "version" in label and value:
                self.metadata_versions.append(value)
            if "publish" in label and value and not self.published:
                self.published = value
        elif tag == "time" and not self.published:
            self.published = attrs.get("datetime", "").strip()

    def _capture_json_ld(self, text: str) -> None:
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            return
        for mapping in _mappings(payload):
            value = mapping.get("version")
            if isinstance(value, str):
                self.metadata_versions.append(value)
            if not self.published:
                for key in ("datePublished", "dateModified"):
                    candidate = mapping.get(key)
                    if isinstance(candidate, str):
                        self.published = candidate
                        break


def _mappings(value: object) -> Iterable[dict[str, object]]:
    if isinstance(value, dict):
        yield value
        for nested in value.values():
            yield from _mappings(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from _mappings(nested)


def _version_details(parser: _DocumentParser) -> tuple[str | None, str]:
    if "Unreal Engine 5.8 Documentation" in parser.title:
        return "5.8", f"title: {parser.title}"
    if any(value == "5.8" for value in parser.version_selector_values):
        return "5.8", "version selector: 5.8"
    if any(value == "5.8" for value in parser.metadata_versions):
        return "5.8", "structured metadata: 5.8"
    return None, ""


def extract_page(html_text: str, requested_url: str) -> ExtractedPage:
    """Extract visible article content and official links from one Epic document."""
    parser = _DocumentParser()
    parser.feed(html_text)
    parser.close()
    canonical_url = canonicalize_epic_url(requested_url)
    official_links: list[OfficialLink] = []
    seen_urls: set[str] = set()
    for text, href in parser.links:
        try:
            url = canonicalize_epic_url(urljoin(canonical_url, href))
        except ValueError:
            continue
        if url not in seen_urls:
            seen_urls.add(url)
            official_links.append(OfficialLink(text=text, url=url))
    labels: list[str] = []
    article_text = _normalise(" ".join(parser.visible_text)).casefold()
    for key, label in _FEATURE_LABELS.items():
        if key in article_text:
            labels.append(label)
    ue_version, version_evidence = _version_details(parser)
    fingerprint = "\n".join(f"{kind}:{text}" for kind, text in parser.content)
    return ExtractedPage(
        requested_url=requested_url,
        canonical_url=canonical_url,
        title=parser.title,
        ue_version=ue_version,
        version_evidence=version_evidence,
        published=parser.published,
        headings=tuple(parser.headings),
        paragraphs=tuple(parser.paragraphs),
        code_blocks=tuple(parser.code_blocks),
        official_links=tuple(official_links),
        feature_labels=tuple(labels),
        content_sha256=sha256(fingerprint.encode("utf-8")).hexdigest(),
    )


def extract_taxonomy(
    html_text: str, index_url: str, categories: tuple[str, ...]
) -> dict[str, tuple[str, ...]]:
    """Map required index headings to unique official documentation links."""
    grouped: dict[str, list[str]] = {category: [] for category in categories}
    taxonomy_parser = _TaxonomyParser(categories)
    taxonomy_parser.feed(html_text)
    taxonomy_parser.close()
    for category, href in taxonomy_parser.links:
        try:
            canonical = canonicalize_epic_url(urljoin(index_url, href))
        except ValueError:
            continue
        if canonical not in grouped[category] and not any(canonical in urls for urls in grouped.values()):
            grouped[category].append(canonical)
    return {category: tuple(grouped[category]) for category in categories}


class _TaxonomyParser(HTMLParser):
    def __init__(self, categories: tuple[str, ...]) -> None:
        super().__init__(convert_charrefs=True)
        self.categories = set(categories)
        self._stack: list[str] = []
        self._main_depth: int | None = None
        self._blocked_depth = 0
        self._heading_parts: list[str] | None = None
        self._heading_links: list[str] = []
        self._current_category: str | None = None
        self.links: list[tuple[str, str]] = []

    @property
    def in_main(self) -> bool:
        return self._main_depth is not None and self._blocked_depth == 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.casefold()
        self._stack.append(tag)
        if tag == "main" and self._main_depth is None:
            self._main_depth = len(self._stack)
        if self._main_depth is not None and tag in _BLOCKED_TAGS:
            self._blocked_depth += 1
        if self.in_main and tag == "h2":
            self._heading_parts = []
            self._heading_links = []
        if self.in_main and tag == "a":
            href = dict(attrs).get("href")
            if self._heading_parts is not None and href:
                self._heading_links.append(href)
            elif self._current_category is not None and href:
                self.links.append((self._current_category, href))
        if self.in_main and tag == "block-dir-item-md" and self._current_category is not None:
            href = dict(attrs).get("href")
            if href:
                self.links.append((self._current_category, href))

    def handle_endtag(self, tag: str) -> None:
        tag = tag.casefold()
        if self.in_main and tag == "h2" and self._heading_parts is not None:
            heading = _normalise("".join(self._heading_parts))
            self._current_category = heading if heading in self.categories else None
            if self._current_category is not None:
                self.links.extend((self._current_category, href) for href in self._heading_links)
            self._heading_parts = None
            self._heading_links = []
        if self._main_depth is not None and tag in _BLOCKED_TAGS and self._blocked_depth:
            self._blocked_depth -= 1
        if tag == "main" and self._main_depth == len(self._stack):
            self._main_depth = None
        if self._stack:
            self._stack.pop()

    def handle_data(self, data: str) -> None:
        if self.in_main and self._heading_parts is not None:
            self._heading_parts.append(data)
