"""Fixture contracts for the UE 5.8 dedicated-server wiki verifier."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest


MODULE_PATH = Path(__file__).with_name("verify_ue58_wiki.py")
ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-07-17"
CATEGORIES = [
    "Basics",
    "Managing Sessions",
    "Network Multiplayer Programming",
    "Iris Replication System",
    "Replication Graph",
    "Replay System",
    "Deploying Multiplayer Games",
    "Debugging and Optimization",
    "Tutorials and Examples",
]
ARTICLES = [
    "ue58-dedicated-server-handbook.md",
    "ue58-authority-replication-rpcs.md",
    "ue58-iris-and-replication-graph.md",
    "ue58-sessions-eos-common-user-lyra.md",
    "ue58-build-cook-package-run.md",
    "ue58-network-testing-debugging-profiling.md",
    "ue58-deployment-operations-replays-security.md",
]
FIXTURE_INGESTED_RECORDS = 10
HANDBOOK_SUBJECT = "UE 5.8 Dedicated-Server Handbook"
ADDED_ARTICLES = [
    "Build, Cook, Package, and Run",
    "Authority, Replication, RPCs, Ownership, and Movement",
    "Iris and Replication Graph",
    "Sessions, EOS, Common User, and Lyra",
    "Testing, Network Emulation, Debugging, and Profiling",
    "Deployment, Operations, Replays, and Security",
]
CASCADE_UPDATES = [
    "Backend to Game-Backend Learning Path",
    "GAMES104 Game-Engine Study Guide",
]


def load_module():
    spec = importlib.util.spec_from_file_location("verify_ue58_wiki", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


MODULE = load_module()


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def article_path(name: str) -> str:
    return f"wiki/unreal-engine/{name}"


def raw_text(title: str, category: str, consumer: str, source: str) -> str:
    return "\n".join((
        f"# {title}",
        "",
        f"> Source: {source}",
        f"> Collected: {DATE}",
        "> Published: Unknown",
        "> Unreal Engine: 5.8",
        f"> Category: {category}",
        "> Scope: taxonomy",
        f"> Consumed by: [Fixture]({consumer})",
        "",
        "## Version Evidence",
        "fixture title confirms Unreal Engine 5.8",
        "",
    ))


def wiki_text(name: str, raw_paths: list[str]) -> str:
    peers = [other for other in ARTICLES if other != name][:2]
    see_also = "\n".join(f"- [{peer[:-3]}]({peer})" for peer in peers)
    raw_links = "\n".join(f"- [Archived source](../../{raw_path})" for raw_path in raw_paths)
    raw_metadata = "; ".join(
        f"[Archived source](../../{raw_path})" for raw_path in raw_paths
    )
    return f"""# {name[:-3].replace('-', ' ').title()}

> Sources: Epic Games, Unreal Engine 5.8 documentation, {DATE}
> Raw: {raw_metadata}
> Updated: {DATE}

## Sources

- [Epic documentation](https://dev.epicgames.com/documentation/en-us/unreal-engine/fixture)

## Raw

{raw_links}

```mermaid
flowchart LR
  Client --> Server
```

## Backend lens

Fixture explanation.

## Lyra trace

Fixture trace.

## Verification exercise

Fixture check.

## See Also

{see_also}
"""


class FixtureRepository:
    def __init__(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.root = Path(self._temporary.name)
        self._build()

    def __enter__(self) -> Path:
        return self.root

    def __exit__(self, *_args: object) -> None:
        self._temporary.cleanup()

    def _build(self) -> None:
        records = []
        for index, category in enumerate(CATEGORIES + ["Basics"]):
            article = article_path(ARTICLES[index % len(ARTICLES)])
            raw_path = f"raw/unreal-engine/ue58-dedicated-server/fixture-{index}.md"
            source = f"https://dev.epicgames.com/documentation/en-us/unreal-engine/fixture-{index}"
            text = raw_text(f"Fixture {index}", category, f"../../../{article}", source)
            target = self.root / raw_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
            records.append({
                "id": f"fixture-{index}",
                "canonical_url": source,
                "category": category,
                "collected": DATE,
                "raw_path": raw_path,
                "raw_sha256": sha256(text),
                "scope_reason": "taxonomy",
                "status": "ingested",
                "title": f"Fixture {index}",
                "ue_version": "5.8",
                "version_evidence": "fixture title confirms Unreal Engine 5.8",
                "wiki_consumers": [article],
            })
        manifest = {
            "schema_version": 1,
            "collection": "UE 5.8 dedicated server documentation",
            "ue_version": "5.8",
            "collected": DATE,
            "seed_url": "https://dev.epicgames.com/documentation/en-us/unreal-engine/networking-and-multiplayer-in-unreal-engine",
            "required_categories": CATEGORIES,
            "summary": {"records": len(records), "rendered": len(records), "status_counts": {"ingested": len(records)}},
            "expected_ingested_records": len(records),
            "records": records,
        }
        manifest_path = self.root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

        by_article = {article_path(name): [] for name in ARTICLES}
        for record in records:
            by_article[record["wiki_consumers"][0]].append(record["raw_path"])
        for article, raw_paths in by_article.items():
            assert raw_paths
            target = self.root / article
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(wiki_text(target.name, raw_paths), encoding="utf-8")

        rows = "\n".join(
            f"| [{name[:-3]}](unreal-engine/{name}) | Fixture article | "
            f"{len(by_article[article_path(name)])} | {DATE} |"
            for name in ARTICLES
        )
        (self.root / "wiki/index.md").parent.mkdir(parents=True, exist_ok=True)
        (self.root / "wiki/index.md").write_text(
            "# Knowledge Base Index\n\n| Article | Summary | Sources | Updated |\n"
            "|---|---|---:|---|\n" + rows + "\n",
            encoding="utf-8",
        )
        additions = "\n".join(f"- Added: {title}" for title in ADDED_ARTICLES)
        updates = "\n".join(f"- Updated: {title}" for title in CASCADE_UPDATES)
        (self.root / "wiki/log.md").write_text(
            f"## [{DATE}] ingest | {HANDBOOK_SUBJECT}\n{additions}\n{updates}\n\n"
            f"## [{DATE}] lint | 0 issues found, 0 auto-fixed\n",
            encoding="utf-8",
        )


def fixture_repository() -> FixtureRepository:
    return FixtureRepository()


def validate_fixture(root: Path) -> list[str]:
    return MODULE._validate(root, expected_ingested_records=FIXTURE_INGESTED_RECORDS)


def mutate(name: str) -> Path:
    fixture = FixtureRepository()
    temporary = tempfile.mkdtemp()
    root = Path(temporary) / "repository"
    shutil.copytree(fixture.root, root)
    fixture._temporary.cleanup()
    # The registered cleanup is deliberately owned by the test case below.
    if name == "duplicate_url":
        manifest = root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        payload["records"][1]["canonical_url"] = payload["records"][0]["canonical_url"]
        manifest.write_text(json.dumps(payload), encoding="utf-8")
    elif name in {"canonical_url_query", "canonical_url_fragment", "canonical_url_legacy_path"}:
        manifest = root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        if name == "canonical_url_query":
            payload["records"][0]["canonical_url"] += "?lang=en-US"
        elif name == "canonical_url_fragment":
            payload["records"][0]["canonical_url"] += "#overview"
        else:
            payload["records"][0]["canonical_url"] = payload["records"][0][
                "canonical_url"
            ].replace("/documentation/en-us/unreal-engine/", "/documentation/unreal-engine/")
        manifest.write_text(json.dumps(payload), encoding="utf-8")
    elif name == "missing_id":
        manifest = root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        payload["records"][0]["id"] = None
        manifest.write_text(json.dumps(payload), encoding="utf-8")
    elif name == "duplicate_id":
        manifest = root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        payload["records"][1]["id"] = payload["records"][0]["id"]
        manifest.write_text(json.dumps(payload), encoding="utf-8")
    elif name == "noncanonical_id":
        manifest = root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        payload["records"][0]["id"] = "arbitrary-unique-id"
        manifest.write_text(json.dumps(payload), encoding="utf-8")
    elif name == "non_ingested_source_fields":
        manifest = root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        payload["records"].append({
            "id": "unavailable-prerequisite",
            "canonical_url": (
                "https://dev.epicgames.com/documentation/en-us/unreal-engine/"
                "unavailable-prerequisite"
            ),
            "category": "Network Multiplayer Programming",
            "scope_reason": "required_prerequisite",
            "status": "unavailable",
            "status_reason": "HTTP 404",
            "title": "",
            "ue_version": None,
            "version_evidence": "",
            "wiki_consumers": [],
            "raw_path": (
                "raw/unreal-engine/ue58-dedicated-server/unavailable-prerequisite.md"
            ),
            "raw_sha256": "0" * 64,
            "content_sha256": "1" * 64,
        })
        manifest.write_text(json.dumps(payload), encoding="utf-8")
    elif name == "remove_category":
        manifest = root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        payload["records"] = [r for r in payload["records"] if r["category"] != CATEGORIES[-1]]
        manifest.write_text(json.dumps(payload), encoding="utf-8")
    elif name == "delete_raw":
        (root / "raw/unreal-engine/ue58-dedicated-server/fixture-0.md").unlink()
    elif name == "remove_article_raw_link":
        path = root / article_path(ARTICLES[0])
        path.write_text(path.read_text(encoding="utf-8").replace("../../raw/", "../../missing/"), encoding="utf-8")
    elif name == "extra_article_raw_link":
        path = root / article_path(ARTICLES[0])
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                "\n> Updated:",
                "; [Unexpected source](../../raw/unreal-engine/ue58-dedicated-server/fixture-1.md)\n> Updated:",
                1,
            ),
            encoding="utf-8",
        )
    elif name == "wrong_consumer":
        path = root / "raw/unreal-engine/ue58-dedicated-server/fixture-0.md"
        path.write_text(path.read_text(encoding="utf-8").replace(ARTICLES[0], ARTICLES[1]), encoding="utf-8")
    elif name == "broken_link":
        path = root / article_path(ARTICLES[0])
        path.write_text(path.read_text(encoding="utf-8") + "\n[broken](does-not-exist.md)\n", encoding="utf-8")
    elif name == "secret":
        path = root / "raw/unreal-engine/ue58-dedicated-server/fixture-0.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nclient_secret=do-not-publish\n/Users/example/private\n", encoding="utf-8")
    elif name == "publication_manifest":
        path = root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["fixture_note"] = "client_secret=do-not-publish"
        path.write_text(json.dumps(payload), encoding="utf-8")
    elif name == "publication_index_windows_path":
        path = root / "wiki/index.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nC:\\Users\\fixture\n", encoding="utf-8")
    elif name == "publication_article_cache_path":
        path = root / article_path(ARTICLES[0])
        path.write_text(path.read_text(encoding="utf-8") + "\ntmp/ue58-docs\n", encoding="utf-8")
    elif name == "wrong_log":
        path = root / "wiki/log.md"
        path.write_text(path.read_text(encoding="utf-8").replace(ADDED_ARTICLES[0], "Wrong article"), encoding="utf-8")
    elif name == "escape_root":
        path = root / article_path(ARTICLES[0])
        path.write_text(path.read_text(encoding="utf-8") + "\n[escape](../../../../outside.md)\n", encoding="utf-8")
    elif name == "external_url":
        path = root / "raw/unreal-engine/ue58-dedicated-server/fixture-0.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nHTTPS://example.invalid/not-allowed\n", encoding="utf-8")
    elif name == "missing_image":
        path = root / article_path(ARTICLES[0])
        path.write_text(path.read_text(encoding="utf-8") + "\n![missing](missing.png)\n", encoding="utf-8")
    elif name in {"missing_sources_metadata", "missing_raw_metadata"}:
        path = root / article_path(ARTICLES[0])
        prefix = "> Sources:" if name == "missing_sources_metadata" else "> Raw:"
        path.write_text(
            "\n".join(
                line for line in path.read_text(encoding="utf-8").splitlines()
                if not line.startswith(prefix)
            ) + "\n",
            encoding="utf-8",
        )
    elif name == "remove_record_preserves_categories":
        manifest = root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        payload["records"].pop()
        manifest.write_text(json.dumps(payload), encoding="utf-8")
    elif name == "tamper_expected_count":
        manifest = root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        payload["expected_ingested_records"] = 31
        manifest.write_text(json.dumps(payload), encoding="utf-8")
    elif name == "remove_index":
        path = root / "wiki/index.md"
        path.write_text("\n".join(path.read_text(encoding="utf-8").splitlines()[:-1]) + "\n", encoding="utf-8")
    elif name in {"wrong_index_source_count", "missing_index_source_count"}:
        path = root / "wiki/index.md"
        text = path.read_text(encoding="utf-8")
        expected = f"| 2 | {DATE} |"
        replacement = f"| 99 | {DATE} |" if name == "wrong_index_source_count" else f"|  | {DATE} |"
        path.write_text(text.replace(expected, replacement, 1), encoding="utf-8")
    elif name == "remove_log":
        path = root / "wiki/log.md"
        path.unlink()
    else:
        raise ValueError(name)
    return root


class VerifierTests(unittest.TestCase):
    def assertHasIssue(self, root: Path, fragment: str) -> None:
        self.addCleanup(shutil.rmtree, root.parent)
        issues = validate_fixture(root)
        self.assertTrue(any(fragment in issue for issue in issues), f"{fragment!r} not found in {issues!r}")

    def test_complete_fixture_passes(self):
        with fixture_repository() as root:
            self.assertEqual(validate_fixture(root), [])

    def test_duplicate_canonical_url_fails(self):
        self.assertHasIssue(mutate("duplicate_url"), "duplicate canonical_url")

    def test_manifest_requires_exact_canonical_epic_urls(self):
        for mutation in (
            "canonical_url_query", "canonical_url_fragment", "canonical_url_legacy_path",
        ):
            with self.subTest(mutation=mutation):
                self.assertHasIssue(mutate(mutation), "non-Epic canonical_url")

    def test_manifest_requires_nonempty_ids(self):
        self.assertHasIssue(mutate("missing_id"), "invalid id")

    def test_manifest_ids_must_be_unique(self):
        self.assertHasIssue(mutate("duplicate_id"), "duplicate id")

    def test_manifest_id_must_equal_the_canonical_url_slug(self):
        self.assertHasIssue(mutate("noncanonical_id"), "id must match canonical slug")

    def test_non_ingested_records_forbid_raw_hash_and_content_fields(self):
        self.assertHasIssue(
            mutate("non_ingested_source_fields"),
            "non-ingested record contains forbidden source fields",
        )

    def test_missing_category_fails(self):
        self.assertHasIssue(mutate("remove_category"), "missing category")

    def test_missing_raw_record_fails(self):
        self.assertHasIssue(mutate("delete_raw"), "missing raw record")

    def test_unconsumed_raw_record_fails(self):
        self.assertHasIssue(mutate("remove_article_raw_link"), "not consumed")

    def test_article_rejects_extra_existing_raw_link(self):
        self.assertHasIssue(mutate("extra_article_raw_link"), "unexpected raw link")

    def test_manifest_and_article_consumers_must_match(self):
        self.assertHasIssue(mutate("wrong_consumer"), "consumer mismatch")

    def test_broken_internal_link_fails(self):
        self.assertHasIssue(mutate("broken_link"), "broken wiki link")

    def test_secret_and_absolute_home_path_fail(self):
        self.assertHasIssue(mutate("secret"), "forbidden publication content")

    def test_publication_scan_covers_manifest_index_and_articles(self):
        self.assertHasIssue(mutate("publication_manifest"), "forbidden publication content")
        self.assertHasIssue(mutate("publication_index_windows_path"), "forbidden publication content")
        self.assertHasIssue(mutate("publication_article_cache_path"), "forbidden publication content")

    def test_log_requires_exact_handbook_entry(self):
        self.assertHasIssue(mutate("wrong_log"), "missing exact Added log entry")

    def test_relative_links_cannot_escape_repository_root(self):
        self.assertHasIssue(mutate("escape_root"), "wiki link escapes repository root")

    def test_raw_external_urls_are_case_insensitive(self):
        self.assertHasIssue(mutate("external_url"), "non-Epic external URL")

    def test_relative_markdown_image_links_must_resolve(self):
        self.assertHasIssue(mutate("missing_image"), "broken wiki link")

    def test_article_requires_sources_and_raw_metadata_lines(self):
        self.assertHasIssue(mutate("missing_sources_metadata"), "missing Sources metadata")
        self.assertHasIssue(mutate("missing_raw_metadata"), "missing Raw metadata")

    def test_manifest_requires_declared_ingested_record_count(self):
        self.assertHasIssue(mutate("remove_record_preserves_categories"), "ingested record count")

    def test_public_manifest_validator_ignores_tampered_expected_count(self):
        root = mutate("tamper_expected_count")
        self.addCleanup(shutil.rmtree, root.parent)
        issues = MODULE.validate_manifest(root)
        self.assertTrue(any("ingested record count must be 36" in issue for issue in issues), issues)

    def test_pass_count_uses_only_ingested_records(self):
        with fixture_repository() as root:
            manifest = root / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
            payload = json.loads(manifest.read_text(encoding="utf-8"))
            payload["records"].append({
                "id": "excluded-fixture",
                "canonical_url": "https://dev.epicgames.com/documentation/en-us/unreal-engine/excluded-fixture",
                "category": "",
                "scope_reason": "explicit_companion",
                "status": "excluded",
                "title": "Excluded fixture",
                "ue_version": "5.8",
                "version_evidence": "fixture",
                "wiki_consumers": [],
            })
            manifest.write_text(json.dumps(payload), encoding="utf-8")
            self.assertEqual(MODULE.ingested_record_count(payload), FIXTURE_INGESTED_RECORDS)

    def test_index_and_log_contracts_fail_when_missing(self):
        self.assertHasIssue(mutate("remove_index"), "missing index entry")
        self.assertHasIssue(mutate("remove_log"), "missing ingest log entry")

    def test_index_source_counts_are_derived_from_manifest_and_article_consumers(self):
        self.assertHasIssue(mutate("wrong_index_source_count"), "index source count")
        self.assertHasIssue(mutate("missing_index_source_count"), "index source count")

    def test_existing_learning_paths_link_to_ue58_handbook(self):
        for path in (
            ROOT / "wiki/games-courses/backend-to-game-engine-learning-path.md",
            ROOT / "wiki/games-courses/games104-game-engine-study-guide.md",
        ):
            text = path.read_text(encoding="utf-8")
            self.assertIn("../unreal-engine/ue58-dedicated-server-handbook.md", text)

    def test_backend_route_links_all_ue58_articles_in_prescribed_order(self):
        text = (
            ROOT / "wiki/games-courses/backend-to-game-engine-learning-path.md"
        ).read_text(encoding="utf-8")
        ordered_names = (
            "ue58-dedicated-server-handbook.md",
            "ue58-build-cook-package-run.md",
            "ue58-authority-replication-rpcs.md",
            "ue58-sessions-eos-common-user-lyra.md",
            "ue58-network-testing-debugging-profiling.md",
            "ue58-iris-and-replication-graph.md",
            "ue58-deployment-operations-replays-security.md",
        )
        positions = [text.find(f"../unreal-engine/{name}") for name in ordered_names]
        self.assertTrue(all(position >= 0 for position in positions), positions)
        self.assertEqual(positions, sorted(positions))

    def test_index_has_unreal_engine_topic_and_all_articles(self):
        index = (ROOT / "wiki/index.md").read_text(encoding="utf-8")
        self.assertIn("## unreal-engine", index)
        for article in ARTICLES:
            self.assertEqual(index.count(article), 1)

    def test_live_index_declares_the_design_source_counts(self):
        index_lines = (ROOT / "wiki/index.md").read_text(encoding="utf-8").splitlines()
        expected = {
            "ue58-dedicated-server-handbook.md": 7,
            "ue58-build-cook-package-run.md": 7,
            "ue58-authority-replication-rpcs.md": 10,
            "ue58-iris-and-replication-graph.md": 5,
            "ue58-sessions-eos-common-user-lyra.md": 4,
            "ue58-network-testing-debugging-profiling.md": 9,
            "ue58-deployment-operations-replays-security.md": 3,
        }
        for article, count in expected.items():
            with self.subTest(article=article):
                row = next(line for line in index_lines if article in line)
                self.assertRegex(row, rf"\|\s*{count}\s*\|\s*{DATE}\s*\|$")

    def test_live_manifest_and_raw_tree_include_the_four_corrected_companions(self):
        manifest_path = (
            ROOT / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
        )
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        expected = {
            "remote-procedure-calls-in-unreal-engine": [
                "wiki/unreal-engine/ue58-authority-replication-rpcs.md"
            ],
            "understanding-networked-movement-in-the-character-movement-component-for-unreal-engine": [
                "wiki/unreal-engine/ue58-authority-replication-rpcs.md"
            ],
            "actor-relevancy-in-unreal-engine": [
                "wiki/unreal-engine/ue58-authority-replication-rpcs.md"
            ],
            "networking-insights-in-unreal-engine": [
                "wiki/unreal-engine/ue58-network-testing-debugging-profiling.md"
            ],
        }
        records = {record["id"]: record for record in payload["records"]}
        self.assertEqual(MODULE.ingested_record_count(payload), 36)
        for identifier, consumers in expected.items():
            with self.subTest(identifier=identifier):
                record = records.get(identifier)
                self.assertIsNotNone(record)
                assert record is not None
                self.assertEqual(record["status"], "ingested")
                self.assertEqual(record["scope_reason"], "explicit_companion")
                self.assertEqual(record["wiki_consumers"], consumers)
                raw_path = ROOT / record["raw_path"]
                self.assertTrue(raw_path.is_file())
                self.assertEqual(hashlib.sha256(raw_path.read_bytes()).hexdigest(), record["raw_sha256"])
