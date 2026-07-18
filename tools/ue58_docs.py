"""Dependency-free extraction helpers for the UE 5.8 documentation pipeline."""

from dataclasses import dataclass
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from typing import Iterable, Mapping, Sequence
from urllib.parse import quote, unquote, urljoin, urlsplit, urlunsplit


_DOCUMENTATION_PREFIX = "/documentation/en-us/unreal-engine/"
_LEGACY_DOCUMENTATION_PREFIX = "/documentation/unreal-engine/"
_HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
_BLOCKED_TAGS = frozenset({"nav", "footer", "button"})
_NON_RENDERED_TAGS = frozenset({"script", "style", "template"})
_CHROME_MARKERS = frozenset({"account", "cookie", "consent", "feedback", "locale", "navigation"})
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
    warning_facts: tuple[str, ...] = ()


@dataclass(frozen=True)
class CuratedSection:
    """Human-reviewed technical synthesis tied to one source heading."""

    source_heading: str
    notes: tuple[str, ...]


@dataclass(frozen=True)
class CuratedCommand:
    """A command copied verbatim from an extracted source code block."""

    label: str
    language: str
    text: str


@dataclass(frozen=True)
class CurationRecord:
    canonical_url: str
    technical_sections: tuple[CuratedSection, ...]
    commands: tuple[CuratedCommand, ...]
    constraints: tuple[str, ...]
    related_official_urls: tuple[str, ...]


_FORBIDDEN_RENDERED_TEXT = (
    "authorization:", "client_secret", "access_token", "set-cookie", "tmp/ue58-docs",
)
_SECRET_ASSIGNMENT = re.compile(
    r"\b(?:client_secret|access_token|refresh_token|api[_-]?key|authorization)\b\s*[:=]\s*[^\s`]+",
    re.IGNORECASE,
)
_AUTHORIZATION = re.compile(r"\bauthorization\s*:\s*[^\n]+", re.IGNORECASE)
_IDENTIFIER_ASSIGNMENT = re.compile(
    r"\b(?:product|sandbox|deployment)[_-]?id\b\s*[:=]\s*(?P<value>[^\s`]+)", re.IGNORECASE
)
_TRACKING_PARAMETERS = re.compile(r"([?&])(?:utm_[^=&\s]+|gclid|fbclid)=[^&#\s]*&?", re.IGNORECASE)
_TRACKING_TOKEN = re.compile(r"\butm_[a-z0-9_]+\b", re.IGNORECASE)
_LOCAL_PATH = re.compile(
    r"(?:~(?:[\\/][^\s`]+)?|/(?:Users|home)/[^\s`]+|[A-Za-z]:[\\/]+Users[\\/][^\s`]+|tmp/ue58-docs(?:[\\/][^\s`]*)?)",
    re.IGNORECASE,
)
_WORD = re.compile(r"[a-z0-9]+(?:['-][a-z0-9]+)*", re.IGNORECASE)
_MAX_DIRECT_QUOTE_WORDS = 11


def _publication_safe(text: str) -> str:
    """Remove data that cannot safely appear in a committed source record."""
    safe = _SECRET_ASSIGNMENT.sub("<redacted>", text)
    safe = _AUTHORIZATION.sub("<redacted>", safe)
    safe = _IDENTIFIER_ASSIGNMENT.sub(_redact_identifier, safe)
    safe = _LOCAL_PATH.sub("<redacted>", safe)
    safe = _TRACKING_PARAMETERS.sub(r"\1", safe)
    safe = _TRACKING_TOKEN.sub("<redacted>", safe)
    safe = safe.replace("?&", "?").replace("?\"", "\"").replace("? ", " ")
    return safe


def _redact_identifier(match: re.Match[str]) -> str:
    """Keep documented local placeholders while redacting portal-assigned IDs."""
    value = match.group("value")
    if re.fullmatch(r"<[^<>\s]+>", value):
        return match.group(0)
    return "<redacted>"


def _require_safe(value: str, field: str) -> None:
    lowered = value.casefold()
    if (
        any(token in lowered for token in _FORBIDDEN_RENDERED_TEXT)
        or "utm_" in lowered
        or _LOCAL_PATH.search(value)
    ):
        raise ValueError(f"{field} contains publication-sensitive text")


def _validate_curation(row: object, page: ExtractedPage, curation: CurationRecord) -> None:
    canonical_url = getattr(row, "canonical_url")
    if curation.canonical_url != canonical_url or page.canonical_url != canonical_url:
        raise ValueError("canonical_url must match the discovered and extracted page")
    if not curation.technical_sections:
        raise ValueError("technical_sections must not be empty")
    source_paragraphs = {_normalise(paragraph) for paragraph in page.paragraphs}
    source_sequence = _normalise(" ".join(page.paragraphs))
    for section in curation.technical_sections:
        if not section.source_heading or section.source_heading not in page.headings:
            raise ValueError("technical_sections source_heading must be an extracted heading")
        _require_safe(section.source_heading, "technical_sections")
        if not section.notes:
            raise ValueError("technical_sections notes must not be empty")
        for note in section.notes:
            normalised = _normalise(note)
            _require_safe(normalised, "technical_sections")
            if _contains_source_prose(normalised, source_paragraphs, source_sequence):
                raise ValueError("technical_sections must not reproduce source prose")
    if (page.feature_labels or page.warning_facts) and not curation.constraints:
        raise ValueError("constraints are required when source warnings are present")
    for constraint in curation.constraints:
        _require_safe(constraint, "constraints")
    for warning in page.warning_facts:
        if any(_contradicts_warning(warning, constraint) for constraint in curation.constraints):
            raise ValueError(f"constraints contradict source warning: {warning}")
        if not any(_covers_warning(warning, constraint) for constraint in curation.constraints):
            raise ValueError(f"constraints must preserve source warning: {warning}")
    source_commands = set(page.code_blocks)
    for command in curation.commands:
        if (
            not command.label or not command.text.strip() or command.text not in source_commands
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,31}", command.language)
        ):
            raise ValueError("commands must be labelled exact extracted code blocks")
        _require_safe(command.label, "commands")
        _require_safe(command.text, "commands")
    official_urls = {link.url for link in page.official_links}
    for url in curation.related_official_urls:
        if url not in official_urls:
            raise ValueError("related_official_urls must be extracted official links")


def _covers_warning(warning: str, constraint: str) -> bool:
    text = constraint.casefold()
    if warning.startswith("platform: "):
        parts = warning.split(": ", 2)
        platform = parts[1]
        qualifier = parts[2] if len(parts) == 3 else ""
        if platform not in text or _contradicts_warning(warning, constraint):
            return False
        if qualifier == "unsupported":
            return "unsupported" in text or "not supported" in text
        if qualifier == "supported":
            return "supported" in text
        if qualifier == "only":
            return "only" in text and "supported" in text
        if qualifier == "conditional":
            return bool(re.search(r"\b(?:when|if|conditional)\b", text))
        if qualifier == "runs-on":
            return bool(re.search(rf"\b(?:runs?|run)\s+on\s+{re.escape(platform)}\b", text))
        return True
    if warning == "opt-in":
        return "opt-in" in text or "opt in" in text
    if warning == "compatibility":
        return "compatib" in text
    if warning == "Use caution when shipping":
        return "caution" in text
    return warning.casefold() in text


def _contradicts_warning(warning: str, constraint: str) -> bool:
    text = constraint.casefold()
    if warning.startswith("platform: "):
        parts = warning.split(": ", 2)
        platform = parts[1]
        qualifier = parts[2] if len(parts) == 3 else ""
        escaped = re.escape(platform)
        if qualifier == "unsupported":
            return bool(re.search(rf"\b{escaped}\b\s+(?:is\s+)?supported\b", text))
        if qualifier in {"supported", "only"}:
            return bool(re.search(
                rf"(?:not|without)\s+{escaped}\b|\b{escaped}\b\s+(?:is\s+)?(?:not\s+)?(?:unsupported|incompatible)",
                text,
            ))
        if qualifier == "runs-on":
            return bool(re.search(rf"(?:does\s+not|not)\s+run\s+on\s+{escaped}\b", text))
        if qualifier == "conditional":
            return "unconditional" in text or "always supported" in text
        return False
    if warning == "opt-in":
        return bool(re.search(r"(?:not\s+opt[ -]in|always enabled|automatically enabled)", text))
    if warning == "compatibility":
        return "incompatible" in text or "not compatible" in text
    if warning == "Use caution when shipping":
        return "no caution" in text or "safe to ship" in text
    return bool(re.search(rf"(?:not\s+|non-){re.escape(warning.casefold())}\b", text))


def _contains_source_prose(note: str, source_paragraphs: set[str], source_sequence: str) -> bool:
    """Reject copied paragraphs and long contiguous direct quotations."""
    if any(paragraph and paragraph in note for paragraph in source_paragraphs):
        return True
    if source_sequence and source_sequence in note:
        return True
    note_words = tuple(word.casefold() for word in _WORD.findall(note))
    for source in (*source_paragraphs, source_sequence):
        source_words = tuple(word.casefold() for word in _WORD.findall(source))
        for source_start, source_word in enumerate(source_words):
            for note_start, note_word in enumerate(note_words):
                if source_word != note_word:
                    continue
                length = 0
                while (
                    source_start + length < len(source_words)
                    and note_start + length < len(note_words)
                    and source_words[source_start + length] == note_words[note_start + length]
                ):
                    length += 1
                    if length > _MAX_DIRECT_QUOTE_WORDS:
                        return True
    return False


def _consumer_link(route: str) -> str:
    if not route.startswith("wiki/") or not route.endswith(".md"):
        raise ValueError(f"invalid wiki consumer route: {route}")
    title = Path(route).stem.replace("-", " ").title()
    return f"[{title}](../../../{route})"


def _record_category_label(row: object) -> str:
    scope_reason = getattr(row, "scope_reason")
    topics = tuple(getattr(row, "companion_topics", ()))
    topic = getattr(row, "companion_topic", None) or (", ".join(topics) if topics else "topic")
    if scope_reason == "required_prerequisite":
        return f"Prerequisite: {topic}"
    if scope_reason == "explicit_companion":
        return f"Companion: {topic}"
    return getattr(row, "category")


def _render_curated_command(command: CuratedCommand) -> str:
    text = _publication_safe(command.text)
    longest_backtick_run = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest_backtick_run + 1)
    return (
        f"### {_publication_safe(command.label)}\n"
        f"{fence}{command.language}\n{text}\n{fence}"
    )


def render_raw_record(row: object, page: ExtractedPage, curation: CurationRecord, collected: str) -> str:
    """Render one reviewed, publication-safe markdown source record."""
    _validate_curation(row, page, curation)
    title = _publication_safe(page.title) or getattr(row, "title")
    category = _record_category_label(row)
    consumers = tuple(getattr(row, "wiki_consumers"))
    consumed_by = ", ".join(_consumer_link(route) for route in consumers) if consumers else "None"
    outline = "\n".join(f"{index}. {_publication_safe(heading)}" for index, heading in enumerate(page.headings, 1)) or "No source headings were extracted."
    technical = "\n\n".join(
        f"### {_publication_safe(section.source_heading)}\n" + "\n".join(
            f"- {_publication_safe(note)}" for note in section.notes
        ) for section in curation.technical_sections
    )
    if curation.commands:
        commands = "\n\n".join(
            _render_curated_command(command) for command in curation.commands
        )
    else:
        commands = "No command or configuration block is present on this source page."
    constraints = list(page.feature_labels) + list(curation.constraints)
    constraint_text = "\n".join(f"- {_publication_safe(value)}" for value in constraints) if constraints else "No platform, feature-status, or compatibility constraint is present on this source page."
    link_text = {link.url: link.text for link in page.official_links}
    related = "\n".join(
        f"- [{_publication_safe(link_text[url]) or url}]({_publication_safe(url)})"
        for url in curation.related_official_urls
    ) or "No related official source was retained."
    rendered = f"""# {title}

> Source: {page.canonical_url}
> Collected: {collected}
> Published: {_publication_safe(page.published) or 'Unknown'}
> Unreal Engine: {page.ue_version or 'Unknown'}
> Category: {_publication_safe(category)}
> Scope: {getattr(row, 'scope_reason')}
> Consumed by: {consumed_by}

## Version Evidence

{_publication_safe(page.version_evidence) or 'No UE version evidence was extracted.'}

## Source Outline

{outline}

## Technical Record

{technical}

## Commands and Configuration

{commands}

## Constraints and Feature Status

{constraint_text}

## Related Official Sources

{related}
"""
    if (
        any(token in rendered.casefold() for token in _FORBIDDEN_RENDERED_TEXT)
        or "utm_" in rendered.casefold()
        or _LOCAL_PATH.search(rendered)
    ):
        raise ValueError("rendered record contains publication-sensitive text")
    return rendered


def build_manifest(
    rows: Sequence[object], raw_records: Mapping[str, str], collected: str,
    category_order: Sequence[str] = (),
) -> dict[str, object]:
    """Create the deterministic source manifest and reciprocal raw hashes."""
    categories = tuple(category_order) or tuple(dict.fromkeys(
        str(getattr(row, "category")) for row in rows if getattr(row, "category", "")
    ))
    category_indexes = {category: index for index, category in enumerate(categories)}
    ordered_rows = sorted(rows, key=lambda row: (
        category_indexes.get(getattr(row, "category"), len(category_indexes)), getattr(row, "canonical_url")
    ))
    records: list[dict[str, object]] = []
    for row in ordered_rows:
        url = getattr(row, "canonical_url")
        record: dict[str, object] = {
            "id": slug_from_url(url),
            "canonical_url": url, "discovered_url": getattr(row, "discovered_url"),
            "title": getattr(row, "title"), "category": getattr(row, "category"),
            "scope_reason": getattr(row, "scope_reason"), "status": getattr(row, "status"),
            "status_reason": getattr(row, "status_reason"), "ue_version": getattr(row, "ue_version"),
            "version_evidence": getattr(row, "version_evidence"), "collected": collected,
            "published": "Unknown", "feature_labels": [],
            "related_official_urls": [], "wiki_consumers": list(getattr(row, "wiki_consumers")),
            "companion_topic": getattr(row, "companion_topic", None),
            "link_depth": getattr(row, "link_depth"), "discovered_from": getattr(row, "discovered_from"),
            "companion_topics": list(getattr(row, "companion_topics", ())),
            "companion_provenance": list(getattr(row, "companion_provenance", ())),
        }
        raw = raw_records.get(url)
        if raw is not None:
            record["raw_path"] = f"raw/unreal-engine/ue58-dedicated-server/{slug_from_url(url)}.md"
            record["raw_sha256"] = sha256(raw.encode("utf-8")).hexdigest()
        records.append(record)
    return {
        "schema_version": 1, "collection": "UE 5.8 dedicated server documentation",
        "ue_version": "5.8", "collected": collected,
        "seed_url": getattr(rows[0], "discovered_from", "") if rows else "",
        "required_categories": list(categories),
        "summary": {
            "records": len(records), "rendered": len(raw_records),
            "status_counts": {status: sum(1 for row in rows if getattr(row, "status") == status)
                              for status in sorted({getattr(row, "status") for row in rows})},
        }, "records": records,
    }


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


def _is_official_raw_code_textarea(tag: str, attrs: Mapping[str, str]) -> bool:
    if tag != "textarea":
        return False
    identifier = attrs.get("id", "").casefold()
    aria_label = _normalise(attrs.get("aria-label", "")).casefold()
    return identifier.startswith("raw-code-") or aria_label == "copy full snippet"


class _DocumentParser(HTMLParser):
    """Collect the small, stable subset of document structure used by ingestion."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._stack: list[str] = []
        self._main_depth: int | None = None
        self._blocked_depth = 0
        self._blocked_opening_depths: set[int] = set()
        self._non_rendered_depth = 0
        self._collectors: list[tuple[str, list[str]]] = []
        self._anchors: list[tuple[str | None, list[str]]] = []
        self._version_collectors: list[tuple[int, list[str]]] = []
        self._visible_times: list[tuple[int, str, list[str]]] = []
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
        if self._main_depth is not None and (
            tag in _BLOCKED_TAGS or _is_chrome_container(tag, attrs_map)
        ):
            self._blocked_depth += 1
            self._blocked_opening_depths.add(len(self._stack))
        if self._main_depth is not None and tag in _NON_RENDERED_TAGS:
            self._non_rendered_depth += 1

        self._capture_metadata(tag, attrs_map, self.in_main)
        if tag == "time" and self.in_main:
            self._visible_times.append((len(self._stack), attrs_map.get("datetime", "").strip(), []))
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
            self._collectors.append(("pre", []))
        elif tag == "code" and "pre" not in self._stack[:-1]:
            self._collectors.append(("code", []))
        elif _is_official_raw_code_textarea(tag, attrs_map):
            self._collectors.append(("raw-code", []))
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
            collector_kind = {
                **{heading: "heading" for heading in _HEADING_TAGS},
                "p": "paragraph",
                "pre": "pre",
                "code": "code",
                "textarea": "raw-code",
            }.get(tag)
            if tag == "code" and "pre" in self._stack[:-1]:
                collector_kind = None
            if collector_kind and self._collectors and self._collectors[-1][0] == collector_kind:
                kind, parts = self._collectors.pop()
                joined = "".join(parts)
                text = joined if kind in {"pre", "raw-code"} else _normalise(joined)
                if text.strip():
                    if kind == "heading":
                        self.headings.append(text)
                        self.content.append(("heading", text))
                    elif kind == "paragraph":
                        self.paragraphs.append(text)
                        self.content.append(("paragraph", text))
                    elif kind == "raw-code" and self.code_blocks and self.content[-1][0] == "code":
                        self.code_blocks[-1] = text
                        self.content[-1] = ("code", text)
                    else:
                        self.code_blocks.append(text)
                        self.content.append(("code", text))

        if tag == "title":
            self.title = _normalise("".join(self._title_parts))
            self._in_title = False
        if tag == "script" and self._json_ld_parts is not None:
            self._capture_json_ld("".join(self._json_ld_parts))
            self._json_ld_parts = None

        self._finish_visible_time(len(self._stack))

        if len(self._stack) in self._blocked_opening_depths and self._blocked_depth:
            self._blocked_depth -= 1
            self._blocked_opening_depths.remove(len(self._stack))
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
            for _, _, parts in self._visible_times:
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

    def _finish_visible_time(self, closing_depth: int) -> None:
        if not self._visible_times:
            return
        opening_depth, _datetime_value, parts = self._visible_times[-1]
        if closing_depth == opening_depth:
            self._visible_times.pop()
            if not self.published:
                self.published = _visible_date(_normalise("".join(parts)))

    def _capture_metadata(self, tag: str, attrs: dict[str, str], visible: bool) -> None:
        if tag == "meta":
            label = " ".join(attrs.get(key, "") for key in ("name", "property", "itemprop")).casefold()
            value = attrs.get("content", "").strip()
            if "version" in label and value:
                self.metadata_versions.append(value)

    def _capture_json_ld(self, text: str) -> None:
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            return
        for mapping in _mappings(payload):
            value = mapping.get("version")
            if isinstance(value, str):
                self.metadata_versions.append(value)


def _is_chrome_container(tag: str, attrs: dict[str, str]) -> bool:
    marker_text = " ".join(
        attrs.get(key, "") for key in ("class", "id", "data-testid", "data-test", "aria-label")
    ).casefold()
    return any(marker in marker_text for marker in _CHROME_MARKERS)


def _warning_facts(paragraphs: Iterable[str], labels: Iterable[str]) -> tuple[str, ...]:
    facts: list[str] = []
    for paragraph in paragraphs:
        lowered = paragraph.casefold()
        for platform in ("windows", "linux", "macos", "mac", "ios", "android", "playstation", "xbox"):
            if re.search(rf"\b{platform}\b", lowered):
                qualifier = _platform_qualifier(lowered, platform)
                if qualifier:
                    facts.append(f"platform: {platform}: {qualifier}")
        if "opt-in" in lowered or "opt in" in lowered:
            facts.append("opt-in")
        if "compatibility" in lowered or "compatible build" in lowered:
            facts.append("compatibility")
    facts.extend(labels)
    return tuple(dict.fromkeys(facts))


def _platform_qualifier(text: str, platform: str) -> str | None:
    escaped = re.escape(platform)
    if re.search(rf"\b{escaped}\b\s+(?:is\s+)?(?:not\s+supported|unsupported)\b", text):
        return "unsupported"
    if re.search(rf"\b(?:runs?|run)\s+on\s+{escaped}\b", text):
        return "runs-on"
    if re.search(rf"\b{escaped}\b.*\b(?:when|if|conditional)\b", text):
        return "conditional"
    if re.search(rf"\b{escaped}\b.*\bonly\b", text):
        return "only"
    if re.search(rf"\b{escaped}\b.*\bsupport(?:ed|s)?\b", text):
        return "supported"
    return None


def _visible_date(value: str) -> str:
    """Retain only an actual date visible to readers; otherwise render Unknown."""
    value = value.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:[T ][0-9:.+-]+)?", value):
        return value
    month = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    if re.search(rf"\b{month}\s+\d{{1,2}},?\s+\d{{4}}\b", value, re.IGNORECASE):
        return value
    if re.search(rf"\b\d{{1,2}}\s+{month}\s+\d{{4}}\b", value, re.IGNORECASE):
        return value
    return ""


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
        warning_facts=_warning_facts(parser.paragraphs, labels),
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
        self._article_depth: int | None = None
        self._saw_article = False
        self._blocked_depth = 0
        self._heading_parts: list[str] | None = None
        self._heading_links: list[str] = []
        self._current_category: str | None = None
        self.links: list[tuple[str, str]] = []

    @property
    def in_main(self) -> bool:
        return self._main_depth is not None and self._blocked_depth == 0

    @property
    def in_taxonomy(self) -> bool:
        return self.in_main and (not self._saw_article or self._article_depth is not None)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.casefold()
        self._stack.append(tag)
        if tag == "main" and self._main_depth is None:
            self._main_depth = len(self._stack)
        if tag == "article" and self._main_depth is not None and self._article_depth is None:
            if not self._saw_article:
                self.links.clear()
            self._saw_article = True
            self._article_depth = len(self._stack)
            self._current_category = None
        if self._main_depth is not None and tag in _BLOCKED_TAGS:
            self._blocked_depth += 1
        if self.in_taxonomy and tag == "h2":
            self._heading_parts = []
            self._heading_links = []
        if self.in_taxonomy and tag == "a":
            href = dict(attrs).get("href")
            if self._heading_parts is not None and href:
                self._heading_links.append(href)
            elif self._current_category is not None and href:
                self.links.append((self._current_category, href))
        if self.in_taxonomy and tag == "block-dir-item-md" and self._current_category is not None:
            href = dict(attrs).get("href")
            if href:
                self.links.append((self._current_category, href))

    def handle_endtag(self, tag: str) -> None:
        tag = tag.casefold()
        if self.in_taxonomy and tag == "h2" and self._heading_parts is not None:
            heading = _normalise("".join(self._heading_parts))
            self._current_category = heading if heading in self.categories else None
            if self._current_category is not None:
                self.links.extend((self._current_category, href) for href in self._heading_links)
            self._heading_parts = None
            self._heading_links = []
        if self._main_depth is not None and tag in _BLOCKED_TAGS and self._blocked_depth:
            self._blocked_depth -= 1
        if tag == "article" and self._article_depth == len(self._stack):
            self._article_depth = None
            self._current_category = None
        if tag == "main" and self._main_depth == len(self._stack):
            self._main_depth = None
        if self._stack:
            self._stack.pop()

    def handle_data(self, data: str) -> None:
        if self.in_taxonomy and self._heading_parts is not None:
            self._heading_parts.append(data)
