# Unreal Engine 5.8 Dedicated-Server Wiki Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ingest the complete public first-party Unreal Engine 5.8 networking and dedicated-server documentation scope into immutable source records and compile it into a seven-article, backend-oriented Karpathy wiki learning path.

**Architecture:** A dependency-light Python pipeline discovers the live UE 5.8 networking taxonomy, canonicalizes and caches official Epic pages, extracts a structured technical record, and writes an immutable manifest plus one Markdown source record per accepted page. A separate verifier enforces category completeness, reciprocal raw/article consumption, link integrity, index/log consistency, redaction, and publication boundaries. Seven hand-curated wiki articles turn the source layer into diagrams, Lyra traces, backend translations, and runnable study exercises.

**Tech Stack:** Python 3.14 standard library, `requests` 2.34, `unittest`, JSON, SHA-256, Markdown, Mermaid, Epic Developer Community UE 5.8 documentation, Karpathy LLM wiki conventions.

## Global Constraints

- Only public, first-party Epic documentation under `dev.epicgames.com/documentation/` is authoritative.
- The target documentation version is exactly Unreal Engine 5.8.
- Cover all nine official networking categories: Basics, Managing Sessions, Network Multiplayer Programming, Iris Replication System, Replication Graph, Replay System, Deploying Multiplayer Games, Debugging and Optimization, and Tutorials and Examples.
- Include only directly required one-hop prerequisites and explicitly justified companion pages for source builds, targets, cooking, packaging, Lyra, Common User, Online Services, and EOS.
- Keep the full fetched-page cache below ignored `tmp/`; do not commit mirrored HTML, images, CSS, JavaScript, or downloadable Epic assets.
- Treat every committed file below `raw/unreal-engine/` as immutable after its first commit.
- Preserve exact commands, configuration fragments, API/class names, feature-status warnings, and platform boundaries; paraphrase explanatory prose instead of publishing a full site mirror.
- Never store Epic credentials, EOS secrets, organization/product/sandbox/deployment identifiers, private portal settings, cookies, or authorization headers.
- Wiki files may use only one topic level: `wiki/unreal-engine/<article>.md`.
- Use relative Markdown links inside wiki files and project-root-relative links only in conversation output.
- Keep Iris labelled Experimental and opt-in wherever it is discussed.
- State explicitly that Iris and Replication Graph are separate alternatives and cannot both drive the same net driver.
- Keep macOS development evidence separate from Windows/Linux/console or hardware-specific production verification.
- Do not claim that a source trace or portable test proves an unavailable native runtime.
- Every accepted source must exist in the manifest, have one raw record, and be consumed by at least one wiki article.
- Every ingest updates both `wiki/index.md` and the append-only `wiki/log.md`.

## File Map

### Ingestion and verification

- `tools/ue58_docs_scope.json` — version, seed URL, category names, companion-selection rules, article routing, and exclusion rules.
- `tools/ue58_docs.py` — shared immutable data models, URL canonicalization, HTML extraction, raw rendering, and manifest generation.
- `tools/ingest_ue58_docs.py` — network/cache/discovery/install CLI.
- `tools/verify_ue58_wiki.py` — deterministic corpus and wiki verifier.
- `tools/test_ingest_ue58_docs.py` — fixture-based discovery, extraction, immutability, and redaction tests.
- `tools/test_verify_ue58_wiki.py` — fixture-based completeness, reciprocal-consumption, index, log, and link tests.
- `tools/fixtures/ue58-docs/networking-index.html` — minimal nine-category Epic-index fixture.
- `tools/fixtures/ue58-docs/dedicated-server.html` — page fixture with 5.8 evidence, commands, links, and headings.
- `tools/fixtures/ue58-docs/iris.html` — Experimental-feature and cross-system fixture.
- `tools/fixtures/ue58-docs/version-mismatch.html` — non-5.8 rejection fixture.
- `tmp/ue58-docs/curation/<canonical-slug>.json` — ignored, manually reviewed
  technical notes used to render publication-safe raw records.

### Source layer

- `raw/unreal-engine/ue58-dedicated-server-source-manifest.json` — immutable machine-readable inventory.
- `raw/unreal-engine/ue58-dedicated-server/<canonical-slug>.md` — one immutable structured source record per accepted page.

### Wiki layer

- `wiki/unreal-engine/ue58-dedicated-server-handbook.md`
- `wiki/unreal-engine/ue58-build-cook-package-run.md`
- `wiki/unreal-engine/ue58-authority-replication-rpcs.md`
- `wiki/unreal-engine/ue58-iris-and-replication-graph.md`
- `wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md`
- `wiki/unreal-engine/ue58-network-testing-debugging-profiling.md`
- `wiki/unreal-engine/ue58-deployment-operations-replays-security.md`

### Cascade updates

- `wiki/games-courses/backend-to-game-engine-learning-path.md`
- `wiki/games-courses/games104-game-engine-study-guide.md`
- `wiki/index.md`
- `wiki/log.md`

---

### Task 1: Define the UE 5.8 scope contract and parsing model

**Files:**

- Create: `tools/ue58_docs_scope.json`
- Create: `tools/ue58_docs.py`
- Create: `tools/test_ingest_ue58_docs.py`
- Create: `tools/fixtures/ue58-docs/networking-index.html`
- Create: `tools/fixtures/ue58-docs/dedicated-server.html`
- Create: `tools/fixtures/ue58-docs/iris.html`
- Create: `tools/fixtures/ue58-docs/version-mismatch.html`

**Interfaces:**

- Produces: `canonicalize_epic_url(url: str) -> str`
- Produces: `slug_from_url(url: str) -> str`
- Produces: `extract_page(html_text: str, requested_url: str) -> ExtractedPage`
- Produces: `extract_taxonomy(html_text: str, index_url: str, categories: tuple[str, ...]) -> dict[str, tuple[str, ...]]`
- Produces dataclass: `ExtractedPage`
- Consumed by Tasks 2–5.

- [ ] **Step 1: Write the failing canonicalization and taxonomy tests**

Add these exact contracts to `tools/test_ingest_ue58_docs.py`:

```python
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).with_name("fixtures") / "ue58-docs"
MODULE_PATH = Path(__file__).with_name("ue58_docs.py")
SPEC = importlib.util.spec_from_file_location("ue58_docs", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)
SCOPE = json.loads(
    Path(__file__).with_name("ue58_docs_scope.json").read_text(encoding="utf-8")
)


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


class CanonicalizationTests(unittest.TestCase):
    def test_canonicalizes_locale_query_fragment_and_trailing_slash(self):
        variants = (
            "https://dev.epicgames.com/documentation/unreal-engine/"
            "networking-overview-for-unreal-engine?lang=en-US#replication",
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/"
            "networking-overview-for-unreal-engine/",
        )
        expected = (
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/"
            "networking-overview-for-unreal-engine"
        )
        self.assertEqual({MODULE.canonicalize_epic_url(url) for url in variants}, {expected})

    def test_rejects_non_epic_and_non_documentation_urls(self):
        for url in (
            "https://forums.unrealengine.com/t/example",
            "https://example.com/documentation/en-us/unreal-engine/example",
            "https://dev.epicgames.com/community/learning/tutorials/example",
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    MODULE.canonicalize_epic_url(url)


class TaxonomyTests(unittest.TestCase):
    def test_extracts_all_nine_categories_without_navigation_duplicates(self):
        taxonomy = MODULE.extract_taxonomy(
            fixture("networking-index.html"),
            SCOPE["seed_url"],
            tuple(SCOPE["required_categories"]),
        )
        self.assertEqual(tuple(taxonomy), tuple(SCOPE["required_categories"]))
        self.assertTrue(all(taxonomy[category] for category in taxonomy))
        flattened = [url for urls in taxonomy.values() for url in urls]
        self.assertEqual(len(flattened), len(set(flattened)))
```

- [ ] **Step 2: Run the focused tests and verify RED**

Run:

```bash
python3 -m unittest \
  tools.test_ingest_ue58_docs.CanonicalizationTests \
  tools.test_ingest_ue58_docs.TaxonomyTests -v
```

Expected: import failure because `tools/ue58_docs.py` and the scope file do not exist.

- [ ] **Step 3: Create the exact scope configuration**

Create `tools/ue58_docs_scope.json` with this top-level contract:

```json
{
  "schema_version": 1,
  "ue_version": "5.8",
  "seed_url": "https://dev.epicgames.com/documentation/en-us/unreal-engine/networking-and-multiplayer-in-unreal-engine",
  "allowed_host": "dev.epicgames.com",
  "allowed_path_prefix": "/documentation/en-us/unreal-engine/",
  "required_categories": [
    "Basics",
    "Managing Sessions",
    "Network Multiplayer Programming",
    "Iris Replication System",
    "Replication Graph",
    "Replay System",
    "Deploying Multiplayer Games",
    "Debugging and Optimization",
    "Tutorials and Examples"
  ],
  "required_companion_topics": [
    "dedicated server setup",
    "Unreal Engine source access and source builds",
    "Lyra for engine source builds",
    "build targets",
    "cooking and packaging",
    "command-line arguments",
    "Common User",
    "Online Services",
    "Epic Online Services with Lyra"
  ],
  "excluded_path_fragments": [
    "/api/",
    "multi-user-replication",
    "pixel-streaming",
    "remote-control"
  ],
  "article_routes": {
    "Basics": [
      "wiki/unreal-engine/ue58-dedicated-server-handbook.md",
      "wiki/unreal-engine/ue58-authority-replication-rpcs.md"
    ],
    "Managing Sessions": [
      "wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md"
    ],
    "Network Multiplayer Programming": [
      "wiki/unreal-engine/ue58-authority-replication-rpcs.md"
    ],
    "Iris Replication System": [
      "wiki/unreal-engine/ue58-iris-and-replication-graph.md"
    ],
    "Replication Graph": [
      "wiki/unreal-engine/ue58-iris-and-replication-graph.md"
    ],
    "Replay System": [
      "wiki/unreal-engine/ue58-deployment-operations-replays-security.md"
    ],
    "Deploying Multiplayer Games": [
      "wiki/unreal-engine/ue58-build-cook-package-run.md",
      "wiki/unreal-engine/ue58-deployment-operations-replays-security.md"
    ],
    "Debugging and Optimization": [
      "wiki/unreal-engine/ue58-network-testing-debugging-profiling.md"
    ],
    "Tutorials and Examples": [
      "wiki/unreal-engine/ue58-dedicated-server-handbook.md"
    ]
  }
}
```

Companion pages receive one of the same seven article routes during the live
scope audit in Task 4.

- [ ] **Step 4: Implement the immutable page model and canonicalization**

Create these types and URL rules in `tools/ue58_docs.py`:

```python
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
    if path.startswith("/documentation/unreal-engine/"):
        path = path.replace(
            "/documentation/unreal-engine/",
            "/documentation/en-us/unreal-engine/",
            1,
        )
    if not path.startswith("/documentation/en-us/unreal-engine/"):
        raise ValueError(f"outside Unreal Engine documentation: {url}")
    return urlunsplit(("https", "dev.epicgames.com", quote(path, safe="/-"), "", ""))
```

`slug_from_url()` returns the final path component after canonicalization and
rejects an empty, non-kebab-case, or longer-than-100-character slug.

- [ ] **Step 5: Implement extraction with the standard library**

Use `html.parser.HTMLParser`; do not add BeautifulSoup or lxml. Restrict text
collection to the main article container, discard navigation/footer/button
chrome, normalize whitespace, preserve ordered headings and pre/code blocks,
canonicalize official documentation links, and compute `content_sha256` from
the normalized heading/paragraph/code sequence.

Version evidence must accept any of:

- document title containing `Unreal Engine 5.8 Documentation`;
- visible version-selector text equal to `5.8`;
- structured metadata containing an exact `5.8` version value.

The extracted page must preserve visible `Experimental`, `Beta`, `Deprecated`,
and `Use caution when shipping` labels in `feature_labels`.

- [ ] **Step 6: Populate minimal deterministic fixtures**

The networking fixture must contain exactly the nine required `<h2>` headings,
one unique official documentation link per heading, a duplicate navigation
link outside `<main>`, and a forum link that must be ignored.

The dedicated-server fixture must contain:

- title/version evidence for UE 5.8;
- headings `Overview`, `Tutorial`, `Build`, `Cook`, and `Test`;
- source-build and Lyra prerequisite links;
- server port `7777`;
- server and client command blocks.

The Iris fixture must contain `Experimental`, `opt-in`, a Replication Graph
link, and a warning that the two systems are separate.

- [ ] **Step 7: Run the focused suite and verify GREEN**

Run:

```bash
python3 -m unittest tools/test_ingest_ue58_docs.py -v
```

Expected: all canonicalization, taxonomy, extraction, feature-label, and
version-mismatch tests pass.

- [ ] **Step 8: Commit the scope and parser**

```bash
git add \
  tools/ue58_docs_scope.json \
  tools/ue58_docs.py \
  tools/test_ingest_ue58_docs.py \
  tools/fixtures/ue58-docs
git commit -m "feat: define UE 5.8 documentation scope"
```

---

### Task 2: Implement live discovery, caching, and bounded companion selection

**Files:**

- Create: `tools/ingest_ue58_docs.py`
- Modify: `tools/ue58_docs.py`
- Modify: `tools/test_ingest_ue58_docs.py`
- Generate locally: `tmp/ue58-docs/pages/`
- Generate locally: `tmp/ue58-docs/discovery.json`

**Interfaces:**

- Consumes: `tools/ue58_docs_scope.json`
- Produces: `fetch_page(session: requests.Session, url: str, cache_dir: Path) -> FetchResult`
- Produces: `discover_scope(scope: dict[str, object], cache_dir: Path) -> DiscoveryReport`
- Produces: `discover_scope_from_fetcher(scope: dict[str, object], fetcher: Callable[[str], FetchResult]) -> DiscoveryReport`
- Produces: `select_companions(report: DiscoveryReport, scope: dict[str, object]) -> DiscoveryReport`
- Produces CLI:

```text
python3 tools/ingest_ue58_docs.py discover \
  --scope tools/ue58_docs_scope.json \
  --cache-dir tmp/ue58-docs \
  --report tmp/ue58-docs/discovery.json
```

- [ ] **Step 1: Add failing network-boundary and cache tests**

Modify the test harness to load `ingest_ue58_docs.py` as `INGEST`, define the
four canonical fixture URLs, and use an injected fake session. The fake
response exposes `status_code`, `headers`, `url`, `text`, and
`raise_for_status()`. Assert:

```python
class DiscoveryTests(unittest.TestCase):
    def test_retry_then_cache_uses_canonical_sha_filename(self):
        session = FakeSession([Timeout(), response(200, fixture("dedicated-server.html"))])
        with tempfile.TemporaryDirectory() as directory:
            result = INGEST.fetch_page(
                session,
                DEDICATED_SERVER_URL,
                Path(directory),
                retries=2,
            )
            cached = INGEST.fetch_page(session, DEDICATED_SERVER_URL, Path(directory))
        self.assertEqual(result.status, "fetched")
        self.assertEqual(cached.status, "cached")
        self.assertEqual(session.request_count, 2)

    def test_failed_or_wrong_version_page_remains_an_explicit_gap(self):
        report = INGEST.discover_scope_from_fetcher(SCOPE, fixture_fetcher())
        statuses = {row.canonical_url: row.status for row in report.pages}
        self.assertEqual(statuses[WRONG_VERSION_URL], "version_mismatch")
        self.assertEqual(statuses[UNAVAILABLE_URL], "unavailable")

    def test_companions_are_one_hop_required_and_topic_justified(self):
        report = INGEST.select_companions(fixture_report(), SCOPE)
        for row in report.pages:
            if row.scope_reason == "required_prerequisite":
                self.assertEqual(row.link_depth, 1)
                self.assertTrue(row.companion_topic)
```

- [ ] **Step 2: Run the focused tests and verify RED**

Run:

```bash
python3 -m unittest tools.test_ingest_ue58_docs.DiscoveryTests -v
```

Expected: failure because `tools/ingest_ue58_docs.py` does not exist.

- [ ] **Step 3: Implement safe fetching and caching**

`fetch_page()` must:

- send a descriptive user agent and `Accept: text/html`;
- use connect/read timeouts `(10, 45)`;
- retry timeouts, connection failures, HTTP 429, and HTTP 5xx at most three
  times with bounded backoff of 1, 2, and 4 seconds;
- reject a redirect outside the official Epic documentation boundary;
- reject non-HTML content;
- cache response bytes, final URL, retrieval timestamp, ETag, Last-Modified,
  status code, and SHA-256 under `tmp/ue58-docs/`;
- never write cookies or authorization headers to the cache metadata;
- use a cached successful response on repeat runs unless `--refresh` is given.

- [ ] **Step 4: Implement taxonomy discovery**

`discover_scope()` fetches the seed, extracts all links assigned to the nine
headings in source order, canonicalizes and deduplicates them, fetches every
taxonomy page, and emits one row per page with:

```python
@dataclass(frozen=True)
class FetchResult:
    requested_url: str
    final_url: str
    status: Literal["fetched", "cached", "unavailable"]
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
    scope_reason: Literal["taxonomy", "required_prerequisite", "explicit_companion"]
    companion_topic: str | None
    link_depth: int
    status: Literal["ingested", "excluded", "unavailable", "version_mismatch"]
    status_reason: str
    ue_version: str | None
    version_evidence: str
    discovered_from: str
    wiki_consumers: tuple[str, ...]


@dataclass(frozen=True)
class DiscoveryReport:
    seed_url: str
    ue_version: str
    pages: tuple[DiscoveryRow, ...]
    category_counts: Mapping[str, int]
    status_counts: Mapping[str, int]
    missing_companion_topics: tuple[str, ...]
```

Taxonomy pages route through `article_routes`. Excluded pages remain in the
report with `status="excluded"` and an exact reason.

- [ ] **Step 5: Implement bounded companion selection**

For each `required_companion_topics` entry, examine only outgoing official
documentation links from already accepted pages. Select the smallest set that
covers every topic using this deterministic ranking:

1. exact topic phrase in link text or target page title;
2. link originates on the dedicated-server or Lyra/EOS page;
3. UE 5.8 version evidence is present;
4. shorter canonical path;
5. lexical URL tie-break.

If no candidate covers a topic, add an `unavailable` row whose
`status_reason` names the missing topic. Do not crawl links from selected
companions.

- [ ] **Step 6: Implement the discovery CLI and report**

The JSON report contains:

```json
{
  "schema_version": 1,
  "seed_url": "https://dev.epicgames.com/documentation/en-us/unreal-engine/networking-and-multiplayer-in-unreal-engine",
  "ue_version": "5.8",
  "generated_at": "ISO-8601 UTC timestamp",
  "category_counts": {},
  "status_counts": {},
  "missing_companion_topics": [],
  "pages": []
}
```

Exit 0 only when all nine categories have at least one discovered row. Exit 2
for incomplete taxonomy discovery. Individual unavailable companion pages stay
in the report and are handled during the Task 4 audit.

- [ ] **Step 7: Run fixture tests and then the live dry run**

Run:

```bash
python3 -m unittest tools/test_ingest_ue58_docs.py -v
python3 tools/ingest_ue58_docs.py discover \
  --scope tools/ue58_docs_scope.json \
  --cache-dir tmp/ue58-docs \
  --report tmp/ue58-docs/discovery.json
```

Expected:

- tests pass;
- live command exits 0;
- `category_counts` contains all nine exact category keys;
- every discovered URL is official Epic documentation;
- no cache file is tracked by Git.

- [ ] **Step 8: Commit the discovery tool**

```bash
git add \
  tools/ingest_ue58_docs.py \
  tools/ue58_docs.py \
  tools/test_ingest_ue58_docs.py
git commit -m "feat: discover UE 5.8 networking documentation"
```

---

### Task 3: Render immutable raw records and the source manifest

**Files:**

- Modify: `tools/ue58_docs.py`
- Modify: `tools/ingest_ue58_docs.py`
- Modify: `tools/test_ingest_ue58_docs.py`

**Interfaces:**

- Produces dataclass: `CurationRecord`
- Produces: `render_raw_record(row: DiscoveryRow, page: ExtractedPage, curation: CurationRecord, collected: str) -> str`
- Produces: `build_manifest(rows: Sequence[DiscoveryRow], raw_records: Mapping[str, str], collected: str) -> dict[str, object]`
- Produces: `install_raw_tree(generated_dir: Path, repository_root: Path) -> tuple[Path, ...]`
- Adds CLI:

```text
python3 tools/ingest_ue58_docs.py render \
  --scope tools/ue58_docs_scope.json \
  --cache-dir tmp/ue58-docs \
  --report tmp/ue58-docs/discovery.json \
  --curation-dir tmp/ue58-docs/curation \
  --output tmp/ue58-docs/generated-raw \
  --collected 2026-07-16
```

- [ ] **Step 1: Add failing raw-format, redaction, and immutability tests**

Assert this exact behavior:

```python
class RawRecordTests(unittest.TestCase):
    def test_raw_record_has_required_metadata_and_sections(self):
        text = MODULE.render_raw_record(
            accepted_row(),
            extracted_page(),
            complete_curation(),
            "2026-07-16",
        )
        for line in (
            "> Source:",
            "> Collected: 2026-07-16",
            "> Published:",
            "> Unreal Engine: 5.8",
            "> Category:",
            "> Scope:",
            "> Consumed by:",
            "## Version Evidence",
            "## Source Outline",
            "## Technical Record",
            "## Commands and Configuration",
            "## Constraints and Feature Status",
            "## Related Official Sources",
        ):
            self.assertIn(line, text)

    def test_secrets_and_tracking_parameters_are_not_rendered(self):
        text = MODULE.render_raw_record(
            secret_row(),
            secret_page(),
            secret_curation(),
            "2026-07-16",
        )
        self.assertNotIn("client_secret", text.casefold())
        self.assertNotIn("authorization:", text.casefold())
        self.assertNotIn("utm_", text.casefold())

    def test_incomplete_curation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "technical_sections"):
            MODULE.render_raw_record(
                accepted_row(),
                extracted_page(),
                incomplete_curation(),
                "2026-07-16",
            )

    def test_install_refuses_to_overwrite_any_existing_raw_file(self):
        with self.assertRaises(FileExistsError):
            INGEST.install_raw_tree(generated_fixture(), repository_with_existing_raw())
```

- [ ] **Step 2: Run the focused tests and verify RED**

Run:

```bash
python3 -m unittest tools.test_ingest_ue58_docs.RawRecordTests -v
```

Expected: missing renderer/installer failures.

- [ ] **Step 3: Implement the reviewed curation contract**

Define:

```python
@dataclass(frozen=True)
class CuratedSection:
    source_heading: str
    notes: tuple[str, ...]


@dataclass(frozen=True)
class CuratedCommand:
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
```

One ignored JSON file per accepted page uses those exact fields. Validation
requires a matching canonical URL, at least one technical section, notes for
every curated section, constraints when the source has feature labels, exact
commands copied only from extracted code blocks, and canonical related URLs
drawn only from `ExtractedPage.official_links`.

- [ ] **Step 4: Implement the structured raw record**

Render one file per accepted page at:

```text
raw/unreal-engine/ue58-dedicated-server/<canonical-slug>.md
```

Use this exact structure:

```markdown
# <official page title>

> Source: <canonical Epic URL>
> Collected: 2026-07-16
> Published: <visible date or Unknown>
> Unreal Engine: 5.8
> Category: <official category or Companion: topic>
> Scope: <taxonomy|required_prerequisite|explicit_companion>
> Consumed by: [<article title>](../../../wiki/unreal-engine/<article>.md)

## Version Evidence

<specific selector, title, or metadata evidence>

## Source Outline

<ordered headings>

## Technical Record

<reviewed technical notes grouped by source heading>

## Commands and Configuration

<reviewed exact code/command/config blocks with explanatory labels>

## Constraints and Feature Status

<platform, experimental, beta, deprecated, opt-in, and compatibility notes>

## Related Official Sources

<reviewed canonical first-party links retained from the page>
```

Do not emit empty code fences. When the page has no command/config blocks, write
`No command or configuration block is present on this source page.`

- [ ] **Step 5: Implement publication-safe normalization**

The fetch/extraction stage supplies evidence; the ignored curation JSON supplies
the human-reviewed technical synthesis. Before rendering:

- remove navigation, cookie, account, feedback, and locale chrome;
- strip URL tracking parameters;
- replace detected product/sandbox/deployment IDs and secret-like assignments
  with `<redacted>`;
- preserve local placeholders such as `<PROJECT_NAME>` and `<PORT_NUMBER>`;
- reject curation notes that reproduce a full source paragraph or the full
  ordered paragraph sequence;
- keep direct prose quotation to short fragments and write the remainder as
  reviewed technical notes;
- retain exact code blocks when required to execute the documented workflow;
- reject a record containing `Authorization:`, `client_secret`, `access_token`,
  `Set-Cookie`, a home-directory path, or the processing-cache path.

- [ ] **Step 6: Implement the manifest and reciprocal hashes**

The manifest top level contains `schema_version`, `collection`, `ue_version`,
`collected`, `seed_url`, `required_categories`, `summary`, and `records`.
Every record contains the design fields plus:

```json
{
  "collected": "2026-07-16",
  "published": "Unknown",
  "content_sha256": "normalized fetched content hash",
  "raw_sha256": "rendered Markdown hash",
  "feature_labels": [],
  "status_reason": "",
  "related_official_urls": []
}
```

Sort records by `(category order, canonical_url)`. Include excluded,
unavailable, and version-mismatch rows without `raw_path` or `raw_sha256`.

- [ ] **Step 7: Implement atomic, no-overwrite installation**

`install_raw_tree()` validates the entire generated tree first, creates missing
directories, and then copies files with exclusive creation mode. If any target
exists, it aborts before copying anything. It must never modify an existing
raw file or manifest.

- [ ] **Step 8: Run tests and verify fixture rendering**

Run:

```bash
python3 -m unittest tools/test_ingest_ue58_docs.py -v
```

Expected: tests pass, including a complete fixture-tree render whose manifest
hashes every generated raw record; no raw repository file has changed.

- [ ] **Step 9: Commit the renderer before installing live data**

```bash
git add \
  tools/ue58_docs.py \
  tools/ingest_ue58_docs.py \
  tools/test_ingest_ue58_docs.py
git commit -m "feat: render immutable UE documentation records"
```

---

### Task 4: Audit the live scope and install the immutable UE 5.8 source corpus

**Files:**

- Create: `raw/unreal-engine/ue58-dedicated-server-source-manifest.json`
- Create: `raw/unreal-engine/ue58-dedicated-server/<canonical-slug>.md` for every accepted manifest record.
- Read only: `tmp/ue58-docs/discovery.json`
- Create locally: `tmp/ue58-docs/curation/<canonical-slug>.json`
- Generate locally: `tmp/ue58-docs/generated-raw/`

**Interfaces:**

- Consumes the Task 2 live discovery report and Task 3 renderer.
- Produces the immutable source layer consumed by Tasks 5–9.

- [ ] **Step 1: Inspect the discovery summary and every non-ingested row**

Run:

```bash
python3 - <<'PY'
import json
from pathlib import Path

report = json.loads(Path("tmp/ue58-docs/discovery.json").read_text())
print(json.dumps(report["category_counts"], indent=2, sort_keys=True))
print(json.dumps(report["status_counts"], indent=2, sort_keys=True))
for row in report["pages"]:
    if row["status"] != "ingested":
        print(row["status"], row["canonical_url"], row["status_reason"])
PY
```

For every gap, verify one of these outcomes:

- retry succeeds and the report is regenerated;
- the page is genuinely unavailable and remains explicit;
- it is not UE 5.8 and remains `version_mismatch`;
- it is excluded by a named design rule.

No unexplained status is accepted.

- [ ] **Step 2: Audit taxonomy coverage against the live index**

Open the seed page and compare every link displayed under each of the nine
headings with the report. Confirm:

- every canonical link is present exactly once;
- localized/query/fragment duplicates collapsed correctly;
- no card was lost because of navigation or lazy-loaded markup;
- no editor-only Multi-User Replication page entered runtime gameplay scope.

If the live page contains markup that the parser missed, first add a failing
fixture/test and fix the parser through the Task 1–3 test cycle, then regenerate
the report and temporary corpus.

- [ ] **Step 3: Audit required companions**

Confirm that the accepted companion set collectively covers:

- dedicated-server setup;
- source access/build;
- Lyra source-build setup;
- targets;
- cooking;
- packaging;
- command-line launch and ports;
- Common User;
- Online Services;
- Lyra with EOS.

Each companion must be one hop from an accepted source or have
`scope_reason="explicit_companion"` with an exact manifest rationale. Reject
broad API reference, marketing, forum, and confidential-platform pages.

- [ ] **Step 4: Curate every accepted source and render the live corpus**

For each `status="ingested"` row, create the ignored curation JSON from the
cached source. Every technical note must name its source heading, every command
must match an extracted code block exactly, and every constraint must preserve
Experimental/Beta/deprecation/platform language. Then run:

```bash
python3 tools/ingest_ue58_docs.py render \
  --scope tools/ue58_docs_scope.json \
  --cache-dir tmp/ue58-docs \
  --report tmp/ue58-docs/discovery.json \
  --curation-dir tmp/ue58-docs/curation \
  --output tmp/ue58-docs/generated-raw \
  --collected 2026-07-16
```

Expected: one generated Markdown record per accepted source plus the immutable
manifest; incomplete or inconsistent curation causes a nonzero exit.

- [ ] **Step 5: Review every generated raw record**

For each accepted record, compare it with the cached source and verify:

- title, URL, version evidence, category, and feature labels are accurate;
- heading order is preserved;
- commands/configuration are exact and fenced with the correct language where
  known;
- technical notes do not reverse authority, ownership, reliability, or
  feature-status meaning;
- Iris warnings and Iris/Replication Graph incompatibility are retained;
- no navigation noise, secrets, account state, local paths, or full-page
  mirrored prose remains.

- [ ] **Step 6: Install the reviewed tree exactly once**

Run:

```bash
python3 tools/ingest_ue58_docs.py install \
  --generated tmp/ue58-docs/generated-raw \
  --root .
```

Expected: creates the source manifest and all accepted raw records; exits 0.
A second identical command must exit 2 and name the existing targets without
changing them.

- [ ] **Step 7: Verify hashes and publication boundaries**

Run:

```bash
python3 -m unittest tools/test_ingest_ue58_docs.py -v
git diff --check -- raw/unreal-engine
git status --short -- raw/unreal-engine tmp/ue58-docs
```

Expected:

- tests pass;
- `tmp/ue58-docs` is absent from Git status;
- only the manifest and structured Markdown source records are untracked;
- every `raw_sha256` and `content_sha256` is a lowercase 64-character hash.

- [ ] **Step 8: Commit the immutable source corpus**

```bash
git add \
  raw/unreal-engine/ue58-dedicated-server-source-manifest.json \
  raw/unreal-engine/ue58-dedicated-server
git commit -m "docs: archive UE 5.8 dedicated-server sources"
```

After this commit, do not edit these raw files. Corrections require a new dated
recovery record and an explicit supersession note.

---

### Task 5: Build the deterministic corpus and wiki verifier

**Files:**

- Create: `tools/verify_ue58_wiki.py`
- Create: `tools/test_verify_ue58_wiki.py`

**Interfaces:**

- Produces: `validate(root: Path) -> list[str]`
- Produces: `validate_manifest(root: Path) -> list[str]`
- Produces: `validate_raw_records(root: Path) -> list[str]`
- Produces: `validate_wiki(root: Path) -> list[str]`
- Produces: `validate_publication_boundary(root: Path) -> list[str]`
- Produces CLI:

```text
python3 tools/verify_ue58_wiki.py --root .
```

- [ ] **Step 1: Write a miniature fixture-repository test harness**

Build temporary fixture repositories entirely in `tools/test_verify_ue58_wiki.py`.
`fixture_repository()` writes a complete nine-category manifest, one raw record
per category, seven minimally valid articles, index rows, and ingest/lint log
entries. `mutate(name)` copies that fixture and applies exactly one named
mutation. Define this assertion helper and add mutations proving each invariant
fails independently:

```python
class VerifierTests(unittest.TestCase):
    def assertHasIssue(self, root: Path, fragment: str) -> None:
        issues = MODULE.validate(root)
        self.assertTrue(
            any(fragment in issue for issue in issues),
            f"{fragment!r} not found in {issues!r}",
        )

    def test_complete_fixture_passes(self):
        with fixture_repository() as root:
            self.assertEqual(MODULE.validate(root), [])

    def test_duplicate_canonical_url_fails(self):
        self.assertHasIssue(mutate("duplicate_url"), "duplicate canonical_url")

    def test_missing_category_fails(self):
        self.assertHasIssue(mutate("remove_category"), "missing category")

    def test_missing_raw_record_fails(self):
        self.assertHasIssue(mutate("delete_raw"), "missing raw record")

    def test_unconsumed_raw_record_fails(self):
        self.assertHasIssue(mutate("remove_article_raw_link"), "not consumed")

    def test_manifest_and_article_consumers_must_match(self):
        self.assertHasIssue(mutate("wrong_consumer"), "consumer mismatch")

    def test_broken_internal_link_fails(self):
        self.assertHasIssue(mutate("broken_link"), "broken wiki link")

    def test_secret_and_absolute_home_path_fail(self):
        self.assertHasIssue(mutate("secret"), "forbidden publication content")

    def test_index_and_log_contracts_fail_when_missing(self):
        self.assertHasIssue(mutate("remove_index"), "missing index entry")
        self.assertHasIssue(mutate("remove_log"), "missing ingest log entry")
```

- [ ] **Step 2: Run the verifier tests and verify RED**

Run:

```bash
python3 -m unittest tools/test_verify_ue58_wiki.py -v
```

Expected: import failure because `tools/verify_ue58_wiki.py` does not exist.

- [ ] **Step 3: Implement manifest and raw validation**

Validate:

- schema version and UE version;
- exact nine-category list and at least one manifest row per category;
- unique `id`, `canonical_url`, and `raw_path`;
- official HTTPS host/path boundary;
- allowed scope reasons and statuses;
- `raw_path`/hash required only for `ingested`;
- existing raw record and matching `raw_sha256`;
- metadata title/source/version/category/consumers match the manifest;
- every raw official link remains inside the public Epic documentation
  boundary;
- no accepted record has empty version evidence.

- [ ] **Step 4: Implement wiki graph validation**

For the seven exact article paths, require:

- one H1;
- `Sources`, `Raw`, and `Updated: 2026-07-16` metadata;
- at least one Mermaid diagram;
- at least one `Backend lens`, `Lyra trace`, and `Verification exercise`
  heading;
- all Raw links resolve and exactly equal the manifest records naming that
  article in `wiki_consumers`;
- all relative Markdown links resolve;
- every accepted raw record is consumed by at least one article;
- every article has at least two valid `See Also` links.

Parse `wiki/index.md` and require one exact row per article, no duplicate row,
and date `2026-07-16`.

Parse `wiki/log.md` and require one ingest entry for the handbook with all six
other articles listed as added/updated, followed later by a lint entry.

- [ ] **Step 5: Implement publication-boundary validation**

Reject, case-insensitively:

- `client_secret`, `access_token`, `authorization: bearer`, `set-cookie`;
- `/Users/`, `/home/`, `C:\\Users\\`;
- `tmp/ue58-docs`;
- embedded `data:` images;
- committed `.html`, `.css`, `.js`, `.png`, `.jpg`, or `.webp` files below
  `raw/unreal-engine/`;
- any non-Epic external URL in a raw record.

Do not reject documented placeholders such as `<PROJECT_NAME>`,
`<PORT_NUMBER>`, or `127.0.0.1:7777`.

- [ ] **Step 6: Implement the CLI**

Print all issues in stable lexical order. Exit 0 and print:

```text
UE 5.8 dedicated-server wiki: PASS (<N> ingested sources, 9 categories, 7 articles)
```

Exit 1 and print `FAIL` plus every issue otherwise.

- [ ] **Step 7: Run fixture tests and observe the expected real-repository RED**

Run:

```bash
python3 -m unittest tools/test_verify_ue58_wiki.py -v
python3 tools/verify_ue58_wiki.py --root .
```

Expected:

- fixture tests pass;
- real verifier fails only because the seven articles, index entries, and log
  entry do not exist yet;
- it reports no source-manifest, raw-hash, category, or publication-boundary
  error.

- [ ] **Step 8: Commit the verifier**

```bash
git add tools/verify_ue58_wiki.py tools/test_verify_ue58_wiki.py
git commit -m "test: enforce UE dedicated-server wiki contracts"
```

---

### Task 6: Write the handbook, build pipeline, and authority articles

**Files:**

- Create: `wiki/unreal-engine/ue58-dedicated-server-handbook.md`
- Create: `wiki/unreal-engine/ue58-build-cook-package-run.md`
- Create: `wiki/unreal-engine/ue58-authority-replication-rpcs.md`

**Interfaces:**

- Consumes the exact Raw records assigned to these article paths by the
  manifest.
- Produces the entry route and the concepts required by the remaining four
  articles.

- [ ] **Step 1: Create the UE 5.8 Dedicated-Server Handbook**

Use the Karpathy article header:

```markdown
# UE 5.8 Dedicated-Server Handbook

> Sources: Epic Games, Unreal Engine 5.8 documentation, 2026-07-16
> Updated: 2026-07-16
```

Insert the `> Raw:` line between Sources and Updated by sorting every manifest
record whose `wiki_consumers` contains this article path and formatting its
title/path as a semicolon-separated relative Markdown link. Apply the same
deterministic rule to all seven articles.

Write these exact sections:

1. `## Overview`
2. `## Backend Lens: A Match Server Is a Continuously Simulated Authority`
3. `## Architecture Illustration`
4. `## Dedicated Server, Listen Server, and Client`
5. `## Prerequisites and Source-Build Boundary`
6. `## End-to-End Lyra Path`
7. `## macOS Development Path and External Verification Gates`
8. `## Reading Route`
9. `## Lyra Trace: Process Start to Two Connected Players`
10. `## Verification Exercise: Server Plus Two Clients`
11. `## Failure Checklist`
12. `## See Also`

The Mermaid architecture must show client presentation/input, session/control
plane, authoritative UE server tick, replication, external identity/
matchmaking/persistence, and observability. Label which edges are control plane
and which carry gameplay state.

The verification exercise must require observable evidence for server startup,
port 7777 or an explicit override, two distinct client connections, map/game
mode, one authoritative action, shutdown, and a truthful platform label.

- [ ] **Step 2: Create Build, Cook, Package, and Run**

Write these exact sections:

1. `## Overview`
2. `## Backend Lens: Build Artifacts Are Target- and Content-Specific`
3. `## Target and Artifact Illustration`
4. `## Source Build and Project Requirements`
5. `## Server and Client Target Rules`
6. `## Build Configurations`
7. `## Maps, Game Modes, and Server Defaults`
8. `## Cooking`
9. `## Staging and Packaging`
10. `## Command Lines, Addresses, and Ports`
11. `## macOS Development Versus Production Deployment`
12. `## Lyra Trace: Target to Cooked Runtime`
13. `## Verification Exercise: Artifact Matrix`
14. `## Troubleshooting`
15. `## See Also`

Include an artifact matrix for Editor, Game, Client, and Server targets. Keep
Epic's Windows-specific tutorial commands labelled as Windows examples and add
a separate macOS conceptual/local-development lane without inventing an Epic
claim that the official Windows tutorial ran on macOS.

- [ ] **Step 3: Create Authority, Replication, RPCs, Ownership, and Movement**

Write these exact sections:

1. `## Overview`
2. `## Backend Lens: Authority Is More Than Database Ownership`
3. `## Replication Flow Illustration`
4. `## Server Authority, Roles, and Proxies`
5. `## Actor Ownership and Connection Routing`
6. `## Replicated Properties and Conditions`
7. `## Remote Procedure Calls`
8. `## Subobjects and Components`
9. `## Relevancy, Priority, Dormancy, and Bandwidth`
10. `## Character Movement Prediction and Correction`
11. `## Execution Order and Eventual Observation`
12. `## Validation and Security Boundaries`
13. `## Lyra Trace: One Predicted Gameplay Action`
14. `## Verification Exercise: Prediction Under Loss`
15. `## Common Backend Misreadings`
16. `## See Also`

The flow diagram must include local input, autonomous proxy prediction, server
RPC/validation, authoritative mutation, replicated state, simulated proxies,
acknowledgement/correction, and cosmetic client-only effects.

- [ ] **Step 4: Run the verifier and fix only these articles' reported issues**

Run:

```bash
python3 tools/verify_ue58_wiki.py --root .
```

Expected: errors for the remaining four articles, index, and log persist.
There must be no Raw-link, consumer, heading, Mermaid, Lyra-trace, or exercise
error for these three articles.

- [ ] **Step 5: Commit the first article set**

```bash
git add \
  wiki/unreal-engine/ue58-dedicated-server-handbook.md \
  wiki/unreal-engine/ue58-build-cook-package-run.md \
  wiki/unreal-engine/ue58-authority-replication-rpcs.md
git commit -m "docs: add UE dedicated-server foundations"
```

---

### Task 7: Write the scaling, online, testing, and operations articles

**Files:**

- Create: `wiki/unreal-engine/ue58-iris-and-replication-graph.md`
- Create: `wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md`
- Create: `wiki/unreal-engine/ue58-network-testing-debugging-profiling.md`
- Create: `wiki/unreal-engine/ue58-deployment-operations-replays-security.md`

**Interfaces:**

- Consumes the exact manifest-assigned Raw records.
- Cross-links to all three Task 6 articles.

- [ ] **Step 1: Create Iris and Replication Graph**

Write these exact sections:

1. `## Overview`
2. `## Backend Lens: Interest Management Is a Per-Tick Query Plan`
3. `## Replication-System Choice Illustration`
4. `## Selection Matrix`
5. `## Iris Status and Opt-In Boundary`
6. `## Iris Operational Flow`
7. `## Net Objects, States, Protocols, Fragments, and Handles`
8. `## Filtering and Prioritization`
9. `## Migration From Generic Replication`
10. `## Replication Graph Architecture`
11. `## Iris and Replication Graph Are Alternatives`
12. `## Scaling and CPU-Cost Reasoning`
13. `## Lyra Trace: Identify the Active Replication Path`
14. `## Verification Exercise: Measure Relevancy Work`
15. `## See Also`

The selection matrix must compare generic replication, Replication Graph, and
Iris by maturity/status, configuration model, interest management, migration
cost, compatibility, and appropriate use. Do not recommend Iris for shipping
without preserving Epic's Experimental caution.

- [ ] **Step 2: Create Sessions, EOS, Common User, and Lyra**

Write these exact sections:

1. `## Overview`
2. `## Backend Lens: Control Plane Versus Gameplay Data Plane`
3. `## Login-to-Match Illustration`
4. `## Identity and Authentication`
5. `## Sessions and Lobbies`
6. `## Online Services Abstraction`
7. `## Common User`
8. `## Epic Online Services`
9. `## Lyra Login, Session, Travel, and Experience Flow`
10. `## What Remains Outside Unreal`
11. `## Failure States and Recovery`
12. `## Lyra Trace: Frontend to Dedicated Server`
13. `## Verification Exercise: Session Failure Matrix`
14. `## Security and Secret Handling`
15. `## See Also`

The diagram must distinguish identity provider, matchmaking/session metadata,
connection address resolution, UE gameplay connection, and persistence. Never
include live developer-portal values.

- [ ] **Step 3: Create Testing, Network Emulation, Debugging, and Profiling**

Write these exact sections:

1. `## Overview`
2. `## Backend Lens: Tail Latency Becomes Visible Correction`
3. `## Test-Lane Illustration`
4. `## PIE, Standalone, Client, and Dedicated-Server Lanes`
5. `## Multi-Process Test Topology`
6. `## Latency, Jitter, Loss, Duplication, and Reordering`
7. `## Logging and Connection Diagnostics`
8. `## Network Insights and Profiling`
9. `## Replication Debugging`
10. `## Metrics and Server Tick Budgets`
11. `## Failure-Injection Matrix`
12. `## Lyra Trace: Diagnose a Late Correction`
13. `## Verification Exercise: Evidence Pack`
14. `## Automation Boundaries`
15. `## See Also`

The evidence pack requires commands/config, server/client logs, a network
emulation setting, one profiler/trace capture, observed correction behavior,
and a conclusion tied to measured evidence.

- [ ] **Step 4: Create Deployment, Operations, Replays, and Security**

Write these exact sections:

1. `## Overview`
2. `## Backend Lens: The Engine Process Is One Part of the Service`
3. `## Production Boundary Illustration`
4. `## Process Lifecycle and Readiness`
5. `## Ports, Addressing, and Fleet Placement`
6. `## Observability and Capacity Signals`
7. `## Graceful Shutdown and Match Completion`
8. `## Replay Architecture and Uses`
9. `## Trust Boundaries and Abuse Resistance`
10. `## Persistence and Backend Integration`
11. `## Deployment Gaps Left to External Infrastructure`
12. `## Lyra Trace: Match Lifecycle`
13. `## Verification Exercise: Operational Runbook`
14. `## Incident Scenarios`
15. `## See Also`

The external-infrastructure section must name orchestration, fleet allocation,
matchmaking at scale, durable player data, secrets, patch rollout, autoscaling,
DDoS mitigation, and cross-region routing as separate concerns unless an Epic
source explicitly places them inside UE.

- [ ] **Step 5: Run the verifier and resolve article-level issues**

Run:

```bash
python3 tools/verify_ue58_wiki.py --root .
```

Expected: all seven article contracts, Raw links, consumer mappings, Mermaid
requirements, Lyra traces, exercises, and See Also links pass. Only cascade,
index, and log issues remain.

- [ ] **Step 6: Commit the second article set**

```bash
git add \
  wiki/unreal-engine/ue58-iris-and-replication-graph.md \
  wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md \
  wiki/unreal-engine/ue58-network-testing-debugging-profiling.md \
  wiki/unreal-engine/ue58-deployment-operations-replays-security.md
git commit -m "docs: add UE networking operations guides"
```

---

### Task 8: Cascade the corpus into the existing learning paths and wiki index

**Files:**

- Modify: `wiki/games-courses/backend-to-game-engine-learning-path.md`
- Modify: `wiki/games-courses/games104-game-engine-study-guide.md`
- Modify: `wiki/index.md`
- Modify: `wiki/log.md`
- Modify: `tools/test_verify_ue58_wiki.py`

**Interfaces:**

- Connects the new `unreal-engine` topic to the existing `games-courses` topic.
- Completes the Karpathy ingest/index/log contract.

- [ ] **Step 1: Add failing cascade assertions**

Add tests requiring:

```python
def test_existing_learning_paths_link_to_ue58_handbook(self):
    for path in (
        ROOT / "wiki/games-courses/backend-to-game-engine-learning-path.md",
        ROOT / "wiki/games-courses/games104-game-engine-study-guide.md",
    ):
        text = path.read_text(encoding="utf-8")
        self.assertIn("../unreal-engine/ue58-dedicated-server-handbook.md", text)

def test_index_has_unreal_engine_topic_and_all_articles(self):
    index = (ROOT / "wiki/index.md").read_text(encoding="utf-8")
    self.assertIn("## unreal-engine", index)
    for article in ARTICLE_PATHS:
        self.assertEqual(index.count(article.name), 1)
```

- [ ] **Step 2: Run the focused tests and verify RED**

Run:

```bash
python3 -m unittest tools.test_verify_ue58_wiki.VerifierTests -v
```

Expected: failures for missing cascade links and index entries.

- [ ] **Step 3: Update the backend learning path**

Add a section named:

```markdown
## UE 5.8 Dedicated-Server Documentation Route
```

Place it before the final capstone. Link all seven new articles and prescribe
this order:

1. handbook;
2. build/cook/package/run;
3. authority/replication/RPCs;
4. sessions/EOS/Common User/Lyra;
5. testing/debugging/profiling;
6. Iris/Replication Graph after the generic path is understood;
7. deployment/operations/replays/security.

Update `Updated` to `2026-07-16`. Do not add Epic raw records to this article's
Raw field because it consumes the compiled UE wiki route, not the Epic pages
directly.

- [ ] **Step 4: Update the GAMES104 study guide**

Add:

```markdown
## UE 5.8 Networking Companion
```

Map GAMES104 lectures 18–19 and the existing lifecycle/headless milestones to
the handbook, authority article, session/Lyra article, testing article, and
operations article. Update `Updated` to `2026-07-16` and add a cross-topic
`See Also` link to the handbook.

- [ ] **Step 5: Add the exact index topic and rows**

Append:

```markdown
## unreal-engine

First-party Unreal Engine 5.8 networking, Lyra, dedicated-server, testing, and operations guidance for backend engineers.

| Article | Summary | Updated |
|---------|---------|---------|
```

Add one row per new article with date `2026-07-16`. Summaries must distinguish
the seven scopes and must not claim platform verification.

Update the existing index rows for the backend learning path and GAMES104 guide
to date `2026-07-16` and summaries that mention the UE 5.8 companion route.

- [ ] **Step 6: Append the ingest log entry**

Append, without reordering or editing earlier entries:

```markdown
## [2026-07-16] ingest | UE 5.8 Dedicated-Server Handbook
- Added: Build, Cook, Package, and Run
- Added: Authority, Replication, RPCs, Ownership, and Movement
- Added: Iris and Replication Graph
- Added: Sessions, EOS, Common User, and Lyra
- Added: Testing, Network Emulation, Debugging, and Profiling
- Added: Deployment, Operations, Replays, and Security
- Updated: Backend to Game-Backend Learning Path
- Updated: GAMES104 Game-Engine Study Guide
```

- [ ] **Step 7: Run tests and the real verifier**

Run:

```bash
python3 -m unittest tools/test_verify_ue58_wiki.py -v
python3 tools/verify_ue58_wiki.py --root .
```

Expected: tests pass. The real verifier now fails only because the final lint
entry has not yet been appended.

- [ ] **Step 8: Commit the cascade and ingest metadata**

```bash
git add \
  wiki/games-courses/backend-to-game-engine-learning-path.md \
  wiki/games-courses/games104-game-engine-study-guide.md \
  wiki/index.md \
  wiki/log.md \
  tools/test_verify_ue58_wiki.py
git commit -m "docs: connect UE server corpus to GAMES curriculum"
```

---

### Task 9: Perform final wiki lint, source audit, and completion verification

**Files:**

- Modify: `wiki/log.md`
- Modify only if deterministic lint requires it:
  `wiki/index.md`
- Modify only if deterministic lint requires it:
  `wiki/unreal-engine/*.md`
- Read only: `raw/unreal-engine/**`

**Interfaces:**

- Produces final deterministic completion evidence.
- Must not modify any committed raw record or manifest.

- [ ] **Step 1: Run the complete deterministic suite**

Run:

```bash
python3 -m unittest \
  tools/test_ingest_ue58_docs.py \
  tools/test_verify_ue58_wiki.py -v
python3 tools/verify_ue58_wiki.py --root .
```

Expected before the lint entry: all unit tests pass; verifier reports only the
missing final lint log entry.

- [ ] **Step 2: Run Karpathy wiki deterministic lint checks**

Check:

- every wiki file except `index.md` and `log.md` appears in the index;
- no index entry points to a missing file;
- all internal links resolve;
- all Raw links resolve;
- all seven UE articles have appropriate reciprocal See Also links;
- the two cascade articles link back into the UE topic;
- no UE article is orphaned.

Auto-fix only deterministic path/index issues. Report factual conflicts,
outdated claims, missing cross-topic references, and conceptual gaps without
silently rewriting them.

- [ ] **Step 3: Perform the immutable-source audit**

Run:

```bash
git diff --exit-code HEAD -- raw/unreal-engine
python3 - <<'PY'
import hashlib
import json
from pathlib import Path

manifest_path = Path("raw/unreal-engine/ue58-dedicated-server-source-manifest.json")
manifest = json.loads(manifest_path.read_text())
for row in manifest["records"]:
    if row["status"] != "ingested":
        continue
    path = Path(row["raw_path"])
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != row["raw_sha256"]:
        raise SystemExit(f"hash mismatch: {path}")
print("immutable UE raw audit: PASS")
PY
```

Expected: no raw diff and every hash matches.

- [ ] **Step 4: Append the final lint entry**

If no issue remains, append:

```markdown
## [2026-07-16] lint | 0 issues found, 0 auto-fixed
```

If deterministic issues were fixed, use the actual nonzero found/fixed counts.
Heuristic findings are reported separately and do not use an inaccurate zero.

- [ ] **Step 5: Run final verification**

Run:

```bash
python3 -m unittest \
  tools/test_ingest_ue58_docs.py \
  tools/test_verify_ue58_wiki.py -v
python3 tools/verify_ue58_wiki.py --root .
git diff --check
git status --short
```

Expected:

- all tests pass;
- verifier prints the exact PASS summary with live ingested-source count,
  nine categories, and seven articles;
- `git diff --check` is clean;
- status contains no `tmp/ue58-docs`, mirrored site assets, credentials, or
  unrelated staged files.

- [ ] **Step 6: Commit the lint result**

```bash
git add wiki/log.md wiki/index.md wiki/unreal-engine
git commit -m "docs: lint UE dedicated-server wiki"
```

- [ ] **Step 7: Review the complete commit range**

Run:

```bash
git log --oneline --reverse ef172245..HEAD
git diff --stat ef172245..HEAD
git diff --name-only ef172245..HEAD
```

Confirm the range contains only:

- the ingestion scope, tools, fixtures, and tests;
- the immutable UE source manifest and records;
- seven UE wiki articles;
- two cascade articles;
- index and append-only log updates;
- this implementation plan.

Do not push until the user asks or the existing publication workflow reaches
its approved push step.
