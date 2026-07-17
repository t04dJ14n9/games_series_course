import importlib.util
import hashlib
import json
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from requests.exceptions import Timeout

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).with_name("fixtures") / "ue58-docs"
sys.path.insert(0, str(Path(__file__).parent))
MODULE_PATH = Path(__file__).with_name("ue58_docs.py")
SPEC = importlib.util.spec_from_file_location("ue58_docs", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)
INGEST_PATH = Path(__file__).with_name("ingest_ue58_docs.py")
INGEST_SPEC = importlib.util.spec_from_file_location("ingest_ue58_docs", INGEST_PATH)
INGEST = importlib.util.module_from_spec(INGEST_SPEC)
assert INGEST_SPEC.loader is not None
sys.modules[INGEST_SPEC.name] = INGEST
INGEST_SPEC.loader.exec_module(INGEST)
SCOPE = json.loads(
    Path(__file__).with_name("ue58_docs_scope.json").read_text(encoding="utf-8")
)

DEDICATED_SERVER_URL = (
    "https://dev.epicgames.com/documentation/en-us/unreal-engine/dedicated-server-setup"
)
IRIS_URL = (
    "https://dev.epicgames.com/documentation/en-us/unreal-engine/iris-replication-system"
)
WRONG_VERSION_URL = (
    "https://dev.epicgames.com/documentation/en-us/unreal-engine/network-multiplayer-programming"
)
UNAVAILABLE_URL = (
    "https://dev.epicgames.com/documentation/en-us/unreal-engine/replay-system"
)


class FakeResponse:
    def __init__(self, status_code: int, text: str, url: str) -> None:
        self.status_code = status_code
        self.text = text
        self.content = text.encode("utf-8")
        self.url = url
        self.history: list[FakeResponse] = []
        self.headers = {"Content-Type": "text/html; charset=utf-8", "ETag": "fixture"}

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeSession:
    def __init__(self, responses: list[object]) -> None:
        self.responses = list(responses)
        self.request_count = 0

    def get(self, _url: str, **_kwargs: object) -> FakeResponse:
        self.request_count += 1
        response = self.responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        assert isinstance(response, FakeResponse)
        return response


def response(status_code: int, html: str, url: str = DEDICATED_SERVER_URL) -> FakeResponse:
    return FakeResponse(status_code, html, url)


def fixture_fetcher():
    pages = {
        SCOPE["seed_url"]: fixture("networking-index.html"),
        DEDICATED_SERVER_URL: fixture("dedicated-server.html"),
        IRIS_URL: fixture("iris.html"),
        WRONG_VERSION_URL: fixture("version-mismatch.html"),
    }

    def fetch(url: str):
        if url == UNAVAILABLE_URL:
            return INGEST.FetchResult(url, url, "unavailable", 503, "", None, None, "fixture unavailable")
        html = pages.get(url)
        if html is None:
            html = "<title>Example | Unreal Engine 5.8 Documentation</title><main><h1>Example</h1></main>"
        return INGEST.FetchResult(url, url, "fetched", 200, html, None, "fixture", "")

    return fetch


def fixture_report():
    source = INGEST.DiscoveryRow(
        canonical_url=DEDICATED_SERVER_URL,
        discovered_url=DEDICATED_SERVER_URL,
        title="Dedicated Server Setup",
        category="Basics",
        scope_reason="taxonomy",
        companion_topic=None,
        link_depth=0,
        status="ingested",
        status_reason="fixture",
        ue_version="5.8",
        version_evidence="fixture",
        discovered_from=SCOPE["seed_url"],
        wiki_consumers=tuple(SCOPE["article_routes"]["Basics"]),
        outgoing_links=tuple(
            MODULE.OfficialLink(topic.title(), f"https://dev.epicgames.com/documentation/en-us/unreal-engine/{index}-guide")
            for index, topic in enumerate(SCOPE["required_companion_topics"], start=1)
        ),
    )
    return INGEST.DiscoveryReport(
        SCOPE["seed_url"], "5.8", (source,), {"Basics": 1}, {"ingested": 1}, ()
    )


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def accepted_row():
    return INGEST.DiscoveryRow(
        DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Dedicated Server Setup", "Basics",
        "taxonomy", None, 0, "ingested", "fixture", "5.8", "fixture",
        SCOPE["seed_url"], ("wiki/unreal-engine/ue58-dedicated-server-handbook.md",),
    )


def extracted_page():
    return MODULE.extract_page(fixture("dedicated-server.html"), DEDICATED_SERVER_URL)


def complete_curation():
    return MODULE.CurationRecord(
        DEDICATED_SERVER_URL,
        (MODULE.CuratedSection("Build", ("Create the dedicated server build target.",)),),
        (MODULE.CuratedCommand("Run the server", "shell", "MyGameServer -log -port=7777"),),
        ("Use a server build target.",),
        ("https://dev.epicgames.com/documentation/en-us/unreal-engine/lyra-sample-game-in-unreal-engine",),
    )


def incomplete_curation():
    return MODULE.CurationRecord(DEDICATED_SERVER_URL, (), (), (), ())


def secret_row():
    return accepted_row()


def secret_page():
    return MODULE.extract_page(
        "<title>Secret | Unreal Engine 5.8 Documentation</title><main><h1>Secret</h1>"
        "<h2>Build</h2><p>client_secret=do-not-publish Authorization: Bearer abc "
        "https://example.invalid/?utm_source=tracking</p><pre>client_secret=do-not-publish</pre></main>",
        DEDICATED_SERVER_URL,
    )


def secret_curation():
    return MODULE.CurationRecord(
        DEDICATED_SERVER_URL,
        (MODULE.CuratedSection("Build", ("Configure the build without credentials.",)),),
        (), ("No credential is included in the record.",), (),
    )


class RawRecordTests(unittest.TestCase):
    def test_raw_record_has_required_metadata_and_sections(self):
        text = MODULE.render_raw_record(accepted_row(), extracted_page(), complete_curation(), "2026-07-17")
        for line in (
            "> Source:", "> Collected: 2026-07-17", "> Published:", "> Unreal Engine: 5.8",
            "> Category:", "> Scope:", "> Consumed by:", "## Version Evidence", "## Source Outline",
            "## Technical Record", "## Commands and Configuration", "## Constraints and Feature Status",
            "## Related Official Sources",
        ):
            self.assertIn(line, text)

    def test_secrets_and_tracking_parameters_are_not_rendered(self):
        text = MODULE.render_raw_record(secret_row(), secret_page(), secret_curation(), "2026-07-17")
        self.assertNotIn("client_secret", text.casefold())
        self.assertNotIn("authorization:", text.casefold())
        self.assertNotIn("utm_", text.casefold())

    def test_exact_command_with_documented_placeholders_is_preserved(self):
        page = MODULE.extract_page(
            "<title>Placeholders | Unreal Engine 5.8 Documentation</title><main>"
            "<h1>Placeholders</h1><h2>Build</h2>"
            "<pre>ProductId=&lt;PROJECT_NAME&gt; SandboxId=&lt;SANDBOX_NAME&gt; Port=&lt;PORT_NUMBER&gt;</pre>"
            "</main>", DEDICATED_SERVER_URL,
        )
        command = "ProductId=<PROJECT_NAME> SandboxId=<SANDBOX_NAME> Port=<PORT_NUMBER>"
        curation = MODULE.CurationRecord(
            DEDICATED_SERVER_URL, (MODULE.CuratedSection("Build", ("Set local project values.",)),),
            (MODULE.CuratedCommand("Configure identifiers", "ini", command),), (), (),
        )
        text = MODULE.render_raw_record(accepted_row(), page, curation, "2026-07-17")
        self.assertIn(command, text)
        self.assertNotIn("<redacted>", text)

    def test_multiline_process_commands_remain_separate_executable_lines(self):
        command = (
            "UnrealEditor.exe MyGame.uproject /Game/Maps/Arena -server -port=7777 -log\n"
            "UnrealEditor.exe MyGame.uproject 127.0.0.1:7777 -game -log"
        )
        page = MODULE.extract_page(
            "<title>Launch | Unreal Engine 5.8 Documentation</title><main>"
            "<h1>Launch</h1><h2>Build</h2><pre><code>"
            f"{command}</code></pre></main>",
            DEDICATED_SERVER_URL,
        )
        curation = MODULE.CurationRecord(
            DEDICATED_SERVER_URL,
            (MODULE.CuratedSection("Build", ("Launch the server before each local client.",)),),
            (MODULE.CuratedCommand("Launch separate processes", "shell", command),),
            (),
            (),
        )

        text = MODULE.render_raw_record(accepted_row(), page, curation, "2026-07-17")

        self.assertIn(f"```shell\n{command}\n```", text)
        self.assertEqual(
            [line.split(maxsplit=1)[0] for line in command.splitlines()],
            ["UnrealEditor.exe", "UnrealEditor.exe"],
        )

    def test_command_fence_is_longer_than_backtick_runs_in_the_exact_source(self):
        command = "before\n```\nafter"
        page = MODULE.extract_page(
            "<title>Fence | Unreal Engine 5.8 Documentation</title><main>"
            f"<h1>Fence</h1><h2>Build</h2><pre>{command}</pre></main>",
            DEDICATED_SERVER_URL,
        )
        curation = MODULE.CurationRecord(
            DEDICATED_SERVER_URL,
            (MODULE.CuratedSection("Build", ("Retain the exact nested fence example.",)),),
            (MODULE.CuratedCommand("Show nested Markdown", "markdown", command),),
            (),
            (),
        )

        text = MODULE.render_raw_record(accepted_row(), page, curation, "2026-07-17")

        self.assertIn("````markdown\nbefore\n```\nafter\n````", text)

    def test_prerequisite_uses_topic_label_instead_of_inherited_taxonomy_category(self):
        row = replace(
            accepted_row(),
            category="Tutorials and Examples",
            scope_reason="required_prerequisite",
            companion_topic="command-line arguments",
            companion_topics=("command-line arguments",),
        )

        text = MODULE.render_raw_record(row, extracted_page(), complete_curation(), "2026-07-17")

        self.assertIn("> Category: Prerequisite: command-line arguments", text)
        self.assertNotIn("> Category: Tutorials and Examples", text)

    def test_installed_dedicated_workflow_is_qualified_as_windows_visual_studio_specific(self):
        record = (
            ROOT
            / "raw/unreal-engine/ue58-dedicated-server/setting-up-dedicated-servers-in-unreal-engine.md"
        ).read_text(encoding="utf-8")
        qualifier = next(
            line for line in record.splitlines()
            if "Windows/Visual Studio-specific" in line
        )

        for source_detail in (
            "File Explorer",
            "Visual Studio",
            "Platforms > Windows",
            "Win64",
            "WindowsServer",
            "WindowsClient",
            ".exe",
        ):
            self.assertIn(source_detail, qualifier)

    def test_rejects_local_home_paths_in_notes_headings_and_commands(self):
        for location, value in (
            ("notes", "/home/alice/.config"), ("headings", r"C:\\Users\\alice\\secret"),
            ("commands", "~/Library/Application Support"), ("notes", "tmp/ue58-docs/pages/cache.html"),
        ):
            with self.subTest(location=location):
                heading = value if location == "headings" else "Build"
                command = value if location == "commands" else "MyGameServer -log -port=7777"
                page = MODULE.ExtractedPage(
                    DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Example | Unreal Engine 5.8 Documentation",
                    "5.8", "fixture", "", ("Example", heading), ("A short source paragraph.",),
                    (command,), (), (), "fixture",
                )
                curation = MODULE.CurationRecord(
                    DEDICATED_SERVER_URL,
                    (MODULE.CuratedSection(heading, (value if location == "notes" else "A reviewed note.",)),),
                    (MODULE.CuratedCommand("Run", "shell", command),), (), (),
                )
                with self.assertRaisesRegex(ValueError, "publication-sensitive"):
                    MODULE.render_raw_record(accepted_row(), page, curation, "2026-07-17")

    def test_rejects_full_or_long_source_prose_but_allows_short_fragment(self):
        paragraph = (
            "Configure the dedicated server target before cooking content and launching a client "
            "because every participant must use the same compatible network build."
        )
        page = MODULE.ExtractedPage(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Example | Unreal Engine 5.8 Documentation",
            "5.8", "fixture", "", ("Example", "Build"), (paragraph,), (), (), (), "fixture",
        )
        for note in (
            f"Reviewer note: {paragraph}", f"{paragraph} This is retained for context.",
            "Configure the dedicated server target before cooking content and launching a client because every participant must use the same compatible network build with additional text.",
        ):
            with self.subTest(note=note):
                curation = MODULE.CurationRecord(
                    DEDICATED_SERVER_URL, (MODULE.CuratedSection("Build", (note,)),), (), (), (),
                )
                with self.assertRaisesRegex(ValueError, "source prose"):
                    MODULE.render_raw_record(accepted_row(), page, curation, "2026-07-17")
        allowed = MODULE.CurationRecord(
            DEDICATED_SERVER_URL,
            (MODULE.CuratedSection("Build", ("The source says to configure the dedicated server target; verify compatible builds before testing.",)),),
            (), (), (),
        )
        self.assertIn("verify compatible builds", MODULE.render_raw_record(accepted_row(), page, allowed, "2026-07-17"))

    def test_incomplete_curation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "technical_sections"):
            MODULE.render_raw_record(accepted_row(), extracted_page(), incomplete_curation(), "2026-07-17")

    def test_install_refuses_to_overwrite_any_existing_raw_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generated = root / "generated"
            target = generated / "raw/unreal-engine/ue58-dedicated-server/example.md"
            target.parent.mkdir(parents=True)
            target.write_text("generated", encoding="utf-8")
            (generated / "source-manifest.json").write_text(json.dumps({"records": [{
                "status": "ingested", "raw_path": "raw/unreal-engine/ue58-dedicated-server/example.md",
                "raw_sha256": hashlib.sha256(b"generated").hexdigest(),
            }]}), encoding="utf-8")
            repository = root / "repository"
            existing = repository / "raw/unreal-engine/ue58-dedicated-server/example.md"
            existing.parent.mkdir(parents=True)
            existing.write_text("existing", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                INGEST.install_raw_tree(generated, repository)
            self.assertEqual(existing.read_text(encoding="utf-8"), "existing")

    def test_install_cli_accepts_root_alias_and_refuses_a_second_install_cleanly(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generated = root / "generated"
            raw = generated / "raw/unreal-engine/ue58-dedicated-server/example.md"
            raw.parent.mkdir(parents=True)
            raw.write_text("generated", encoding="utf-8")
            (generated / "source-manifest.json").write_text(json.dumps({"records": [{
                "status": "ingested",
                "raw_path": "raw/unreal-engine/ue58-dedicated-server/example.md",
                "raw_sha256": hashlib.sha256(b"generated").hexdigest(),
            }]}), encoding="utf-8")
            repository = root / "repository"
            command = (
                sys.executable, str(INGEST_PATH), "install",
                "--generated", str(generated), "--root", str(repository),
            )

            first = subprocess.run(command, capture_output=True, text=True, check=False)
            expected_manifest = (
                repository / "raw/unreal-engine/ue58-dedicated-server-source-manifest.json"
            )
            self.assertTrue(expected_manifest.is_file())
            self.assertFalse((repository / "source-manifest.json").exists())
            second = subprocess.run(command, capture_output=True, text=True, check=False)

            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(second.returncode, 2, second.stderr)
            self.assertIn("refusing to overwrite existing raw record", second.stderr)
            self.assertNotIn("Traceback", second.stderr)

    def test_install_rejects_manifest_hash_mismatch_before_copying(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generated = root / "generated"
            target = generated / "raw/unreal-engine/ue58-dedicated-server/example.md"
            target.parent.mkdir(parents=True)
            target.write_text("generated", encoding="utf-8")
            (generated / "source-manifest.json").write_text(json.dumps({"records": [{
                "status": "ingested", "raw_path": "raw/unreal-engine/ue58-dedicated-server/example.md",
                "raw_sha256": "0" * 64,
            }]}), encoding="utf-8")
            repository = root / "repository"
            with self.assertRaisesRegex(ValueError, "raw_sha256"):
                INGEST.install_raw_tree(generated, repository)
            self.assertFalse(repository.exists())

    def test_install_rejects_unmanifested_raw_file_before_copying(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generated = root / "generated"
            raw_root = generated / "raw/unreal-engine/ue58-dedicated-server"
            raw_root.mkdir(parents=True)
            documented = raw_root / "documented.md"
            documented.write_text("documented", encoding="utf-8")
            (raw_root / "extra.md").write_text("unexpected", encoding="utf-8")
            (generated / "source-manifest.json").write_text(json.dumps({"records": [{
                "status": "ingested", "raw_path": "raw/unreal-engine/ue58-dedicated-server/documented.md",
                "raw_sha256": hashlib.sha256(b"documented").hexdigest(),
            }]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "exactly match"):
                INGEST.install_raw_tree(generated, root / "repository")

    def test_install_rejects_manifest_record_without_its_raw_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generated = root / "generated"
            (generated / "raw/unreal-engine/ue58-dedicated-server").mkdir(parents=True)
            (generated / "source-manifest.json").write_text(json.dumps({"records": [{
                "status": "ingested", "raw_path": "raw/unreal-engine/ue58-dedicated-server/missing.md",
                "raw_sha256": "0" * 64,
            }]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "exactly match"):
                INGEST.install_raw_tree(generated, root / "repository")

    def test_render_omits_source_fields_from_gaps_and_rejects_stale_ingested_cache(self):
        def write_cache(cache_dir, url, html):
            html_path, metadata_path = INGEST._cache_paths(cache_dir, url)
            html_path.parent.mkdir(parents=True, exist_ok=True)
            html_path.write_text(html, encoding="utf-8")
            metadata_path.write_text(json.dumps({
                "final_url": url, "status_code": 200,
                "content_sha256": hashlib.sha256(html.encode("utf-8")).hexdigest(),
            }), encoding="utf-8")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache_dir = root / "cache"
            write_cache(cache_dir, DEDICATED_SERVER_URL, fixture("dedicated-server.html"))
            write_cache(cache_dir, WRONG_VERSION_URL, fixture("version-mismatch.html"))
            mismatch = INGEST.DiscoveryRow(
                WRONG_VERSION_URL, WRONG_VERSION_URL, "Example", "Network Multiplayer Programming",
                "taxonomy", None, 0, "version_mismatch", "fixture", "5.7", "fixture", SCOPE["seed_url"], (),
            )
            report_path = root / "discovery.json"
            report = INGEST.DiscoveryReport(SCOPE["seed_url"], "5.8", (accepted_row(), mismatch), {}, {}, ())
            report_path.write_text(json.dumps(INGEST.report_as_json(report)), encoding="utf-8")
            curation_dir = root / "curation"
            curation_dir.mkdir()
            curation_dir.joinpath("dedicated-server-setup.json").write_text(json.dumps({
                "canonical_url": DEDICATED_SERVER_URL,
                "technical_sections": [{"source_heading": "Build", "notes": ["Create the dedicated server build target."]}],
                "commands": [], "constraints": [], "related_official_urls": [],
            }), encoding="utf-8")
            output = root / "generated"
            INGEST.render_raw_tree(SCOPE, cache_dir, report_path, curation_dir, output, "2026-07-17")
            manifest = json.loads((output / "source-manifest.json").read_text(encoding="utf-8"))
            gap = next(record for record in manifest["records"] if record["status"] == "version_mismatch")
            self.assertTrue(
                {"raw_path", "raw_sha256", "content_sha256"}.isdisjoint(gap),
                gap,
            )

            stale_report = INGEST.DiscoveryReport(SCOPE["seed_url"], "5.8", (accepted_row(),), {}, {}, ())
            report_path.write_text(json.dumps(INGEST.report_as_json(stale_report)), encoding="utf-8")
            stale_cache = root / "stale-cache"
            write_cache(stale_cache, DEDICATED_SERVER_URL, fixture("version-mismatch.html"))
            with self.assertRaisesRegex(ValueError, "no longer matches"):
                INGEST.render_raw_tree(SCOPE, stale_cache, report_path, curation_dir, root / "stale-output", "2026-07-17")

    def test_fixture_tree_render_satisfies_the_manifest_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache_dir = root / "cache"
            html_path, metadata_path = INGEST._cache_paths(cache_dir, DEDICATED_SERVER_URL)
            html_path.parent.mkdir(parents=True)
            html = fixture("dedicated-server.html")
            html_path.write_text(html, encoding="utf-8")
            metadata_path.write_text(json.dumps({
                "final_url": DEDICATED_SERVER_URL, "status_code": 200,
                "content_sha256": hashlib.sha256(html.encode("utf-8")).hexdigest(),
            }), encoding="utf-8")
            report_path = root / "discovery.json"
            report = INGEST.DiscoveryReport(
                SCOPE["seed_url"], "5.8", (accepted_row(),), {"Basics": 1}, {"ingested": 1}, ()
            )
            report_path.write_text(json.dumps(INGEST.report_as_json(report)), encoding="utf-8")
            curation_dir = root / "curation"
            curation_dir.mkdir()
            curation_dir.joinpath("dedicated-server-setup.json").write_text(json.dumps({
                "canonical_url": DEDICATED_SERVER_URL,
                "technical_sections": [{"source_heading": "Build", "notes": ["Create the dedicated server build target."]}],
                "commands": [{"label": "Run the server", "language": "shell", "text": "MyGameServer -log -port=7777"}],
                "constraints": ["Use a server build target."],
                "related_official_urls": ["https://dev.epicgames.com/documentation/en-us/unreal-engine/lyra-sample-game-in-unreal-engine"],
            }), encoding="utf-8")
            output = root / "generated"
            files = INGEST.render_raw_tree(SCOPE, cache_dir, report_path, curation_dir, output, "2026-07-17")
            manifest = json.loads((output / "source-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["collected"], "2026-07-17")
            self.assertEqual(len(manifest["records"]), 1)
            record = manifest["records"][0]
            self.assertEqual(record.get("id"), "dedicated-server-setup")
            raw = output / record["raw_path"]
            self.assertIn(raw, files)
            self.assertEqual(record["raw_sha256"], hashlib.sha256(raw.read_bytes()).hexdigest())
            self.assertEqual(record["content_sha256"], extracted_page().content_sha256)
            self.assertEqual(set(INGEST._generated_files(output)), set(files))

    def test_build_manifest_assigns_the_stable_canonical_slug_id(self):
        manifest = MODULE.build_manifest(
            (accepted_row(),), {DEDICATED_SERVER_URL: "# raw\n"}, "2026-07-17", ("Basics",),
        )

        self.assertEqual(manifest["records"][0].get("id"), "dedicated-server-setup")

    def test_manifest_uses_scope_category_order_and_retains_fetched_gap_hash(self):
        mismatch = INGEST.DiscoveryRow(
            WRONG_VERSION_URL, WRONG_VERSION_URL, "Example", "Network Multiplayer Programming",
            "taxonomy", None, 0, "version_mismatch", "fixture", "5.7", "fixture",
            SCOPE["seed_url"], (),
        )
        basics = accepted_row()
        raw = {DEDICATED_SERVER_URL: "# raw\n"}
        manifest = MODULE.build_manifest(
            (mismatch, basics), raw, "2026-07-17",
            ("Basics", "Network Multiplayer Programming"),
        )
        self.assertEqual([record["canonical_url"] for record in manifest["records"]], [DEDICATED_SERVER_URL, WRONG_VERSION_URL])


class DiscoveryTests(unittest.TestCase):
    def test_fetch_rejects_an_official_final_url_after_an_unsafe_redirect_hop(self):
        final = response(200, fixture("dedicated-server.html"))
        final.history = [response(302, "", "https://example.com/redirect")]
        with tempfile.TemporaryDirectory() as directory:
            result = INGEST.fetch_page(FakeSession([final]), DEDICATED_SERVER_URL, Path(directory), retries=1)
        self.assertEqual(result.status, "unavailable")
        self.assertIn("redirected outside official Epic documentation", result.error)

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
            expected_name = hashlib.sha256(DEDICATED_SERVER_URL.encode("utf-8")).hexdigest()
            self.assertEqual(result.status, "fetched")
            self.assertEqual(cached.status, "cached")
            self.assertEqual(session.request_count, 2)
            self.assertEqual(result.cache_path.name, f"{expected_name}.html")

    def test_path_changing_epic_redirect_can_render_from_the_final_url_cache(self):
        old_url = (
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/old-dedicated-server-slug"
        )
        final_url = (
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/new-dedicated-server-slug"
        )
        redirected = response(200, fixture("dedicated-server.html"), final_url)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache_dir = root / "cache"
            fetched = INGEST.fetch_page(FakeSession([redirected]), old_url, cache_dir, retries=1)

            self.assertEqual(fetched.requested_url, old_url)
            self.assertEqual(fetched.final_url, final_url)
            final_cached = INGEST._cached_result(final_url, cache_dir)
            self.assertIsNotNone(final_cached)
            assert final_cached is not None
            self.assertEqual(final_cached.final_url, final_url)
            _, requested_metadata = INGEST._cache_paths(cache_dir, old_url)
            self.assertEqual(
                json.loads(requested_metadata.read_text(encoding="utf-8"))["requested_url"],
                old_url,
            )

            row = replace(
                accepted_row(), canonical_url=final_url, discovered_url=old_url,
            )
            report_path = root / "discovery.json"
            report_path.write_text(
                json.dumps(INGEST.report_as_json(INGEST.DiscoveryReport(
                    SCOPE["seed_url"], "5.8", (row,), {"Basics": 1}, {"ingested": 1}, (),
                ))),
                encoding="utf-8",
            )
            curation_dir = root / "curation"
            curation_dir.mkdir()
            curation_dir.joinpath("new-dedicated-server-slug.json").write_text(json.dumps({
                "canonical_url": final_url,
                "technical_sections": [{
                    "source_heading": "Build",
                    "notes": ["Create the dedicated server build target."],
                }],
                "commands": [],
                "constraints": [],
                "related_official_urls": [],
            }), encoding="utf-8")
            output = root / "generated"

            files = INGEST.render_raw_tree(
                SCOPE, cache_dir, report_path, curation_dir, output, "2026-07-17",
            )

            self.assertIn(
                output / "raw/unreal-engine/ue58-dedicated-server/new-dedicated-server-slug.md",
                files,
            )

    def test_cache_reuses_any_successful_html_2xx_response(self):
        for status_code in (201, 202):
            with self.subTest(status_code=status_code), tempfile.TemporaryDirectory() as directory:
                url = f"https://dev.epicgames.com/documentation/en-us/unreal-engine/cache-{status_code}"
                session = FakeSession([response(status_code, fixture("dedicated-server.html"), url)])
                fetched = INGEST.fetch_page(session, url, Path(directory))
                cached = INGEST.fetch_page(session, url, Path(directory))
                self.assertEqual(fetched.status, "fetched")
                self.assertEqual(cached.status, "cached")
                self.assertEqual(cached.status_code, status_code)
                self.assertEqual(session.request_count, 1)

    def test_failed_or_wrong_version_page_remains_an_explicit_gap(self):
        report = INGEST.discover_scope_from_fetcher(SCOPE, fixture_fetcher())
        statuses = {row.canonical_url: row.status for row in report.pages}
        self.assertEqual(statuses[WRONG_VERSION_URL], "version_mismatch")
        self.assertEqual(statuses[UNAVAILABLE_URL], "unavailable")

    def test_companions_are_one_hop_required_and_topic_justified(self):
        scope = dict(SCOPE, required_topic_annotations=[], explicit_companions=[])
        report = INGEST.select_companions(fixture_report(), scope)
        companions = [row for row in report.pages if row.scope_reason == "required_prerequisite"]
        self.assertTrue(companions)
        for row in companions:
            self.assertEqual(row.link_depth, 1)
            self.assertTrue(row.companion_topic)

    def test_companion_selection_uses_the_smallest_cover(self):
        topics = ("one", "two", "three", "four", "five", "six")
        scope = dict(SCOPE, required_companion_topics=list(topics))
        links = (
            MODULE.OfficialLink("one two three four", "https://dev.epicgames.com/documentation/en-us/unreal-engine/a"),
            MODULE.OfficialLink("one two five", "https://dev.epicgames.com/documentation/en-us/unreal-engine/b"),
            MODULE.OfficialLink("three four six", "https://dev.epicgames.com/documentation/en-us/unreal-engine/c"),
        )
        source = INGEST.DiscoveryRow(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Dedicated Server Setup", "Basics",
            "taxonomy", None, 0, "ingested", "fixture", "5.8", "fixture", SCOPE["seed_url"], (), links,
        )

        def fetch(url: str):
            return INGEST.FetchResult(url, url, "fetched", 200, fixture("dedicated-server.html"), None, "fixture", "")

        report = INGEST.select_companions(
            INGEST.DiscoveryReport(SCOPE["seed_url"], "5.8", (source,), {"Basics": 1}, {"ingested": 1}, ()),
            scope,
            fetch,
        )
        companions = [row for row in report.pages if row.scope_reason == "required_prerequisite"]
        self.assertEqual({row.canonical_url for row in companions}, {links[1].url, links[2].url})

    def test_selected_companions_are_fetched_and_version_validated(self):
        topics = ("ready", "wrong", "offline")
        scope = dict(SCOPE, required_companion_topics=list(topics))
        links = tuple(
            MODULE.OfficialLink(topic, f"https://dev.epicgames.com/documentation/en-us/unreal-engine/{topic}")
            for topic in topics
        )
        source = INGEST.DiscoveryRow(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Dedicated Server Setup", "Basics",
            "taxonomy", None, 0, "ingested", "fixture", "5.8", "fixture", SCOPE["seed_url"], (), links,
        )
        calls: list[str] = []

        def fetch(url: str):
            calls.append(url)
            if url.endswith("offline"):
                return INGEST.FetchResult(url, url, "unavailable", 404, "", None, None, "HTTP 404")
            html = fixture("version-mismatch.html") if url.endswith("wrong") else fixture("dedicated-server.html")
            return INGEST.FetchResult(url, url, "fetched", 200, html, None, "fixture", "")

        report = INGEST.select_companions(
            INGEST.DiscoveryReport(SCOPE["seed_url"], "5.8", (source,), {"Basics": 1}, {"ingested": 1}, ()),
            scope,
            fetch,
        )
        statuses = {row.canonical_url: row.status for row in report.pages if row.canonical_url in calls}
        self.assertEqual(calls, [link.url for link in links])
        self.assertEqual(statuses[links[0].url], "ingested")
        self.assertEqual(statuses[links[1].url], "version_mismatch")
        self.assertEqual(statuses[links[2].url], "unavailable")

    def test_duplicate_companion_target_unions_topic_coverage(self):
        topics = ("alpha", "beta")
        scope = dict(SCOPE, required_companion_topics=list(topics))
        target = "https://dev.epicgames.com/documentation/en-us/unreal-engine/shared"
        first = INGEST.DiscoveryRow(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Dedicated Server Setup", "Basics",
            "taxonomy", None, 0, "ingested", "fixture", "5.8", "fixture", SCOPE["seed_url"], (),
            (MODULE.OfficialLink("alpha", target),),
        )
        second = INGEST.DiscoveryRow(
            IRIS_URL, IRIS_URL, "Iris", "Iris Replication System",
            "taxonomy", None, 0, "ingested", "fixture", "5.8", "fixture", SCOPE["seed_url"], (),
            (MODULE.OfficialLink("beta", target),),
        )

        def fetch(url: str):
            return INGEST.FetchResult(url, url, "fetched", 200, fixture("dedicated-server.html"), None, "fixture", "")

        report = INGEST.select_companions(
            INGEST.DiscoveryReport(SCOPE["seed_url"], "5.8", (first, second), {"Basics": 1}, {"ingested": 2}, ()),
            scope,
            fetch,
        )
        companions = [row for row in report.pages if row.canonical_url == target]
        self.assertEqual(len(companions), 1)
        self.assertEqual(companions[0].companion_topics, topics)
        self.assertEqual(companions[0].companion_provenance, (DEDICATED_SERVER_URL, IRIS_URL))
        self.assertEqual(report.missing_companion_topics, ())

    def test_topic_specific_consumers_replace_inherited_category_routes(self):
        topics = ("build targets", "command-line arguments")
        build = "wiki/unreal-engine/ue58-build-cook-package-run.md"
        handbook = "wiki/unreal-engine/ue58-dedicated-server-handbook.md"
        authority = "wiki/unreal-engine/ue58-authority-replication-rpcs.md"
        scope = dict(
            SCOPE,
            required_companion_topics=list(topics),
            required_topic_annotations=[],
            explicit_companions=[],
            required_topic_consumers={
                "build targets": [handbook, build],
                "command-line arguments": [handbook, build],
            },
        )
        links = tuple(
            MODULE.OfficialLink(
                topic,
                f"https://dev.epicgames.com/documentation/en-us/unreal-engine/{topic.replace(' ', '-')}",
            )
            for topic in topics
        )
        source = INGEST.DiscoveryRow(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Dedicated Server Setup", "Basics",
            "taxonomy", None, 0, "ingested", "fixture", "5.8", "fixture",
            SCOPE["seed_url"], (authority,), links,
        )

        def fetch(url: str):
            return INGEST.FetchResult(
                url, url, "fetched", 200, fixture("dedicated-server.html"), None, "fixture", ""
            )

        try:
            report = INGEST.select_companions(
                INGEST.DiscoveryReport(
                    SCOPE["seed_url"], "5.8", (source,), {"Basics": 1}, {"ingested": 1}, (),
                ),
                scope,
                fetch,
            )
        except ValueError as error:
            self.fail(f"explicit companion duplicated its one-hop candidate: {error}")
        companions = {
            row.companion_topic: row for row in report.pages
            if row.scope_reason == "required_prerequisite"
        }
        self.assertEqual(set(companions), set(topics))
        for topic in topics:
            self.assertEqual(companions[topic].wiki_consumers, (handbook, build))

    def test_fetched_candidate_title_and_version_evidence_choose_the_target(self):
        topic = "special topic"
        scope = dict(SCOPE, required_companion_topics=[topic])
        short = "https://dev.epicgames.com/documentation/en-us/unreal-engine/a"
        verified = "https://dev.epicgames.com/documentation/en-us/unreal-engine/longer-target"
        source = INGEST.DiscoveryRow(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Dedicated Server Setup", "Basics",
            "taxonomy", None, 0, "ingested", "fixture", "5.8", "fixture", SCOPE["seed_url"], (),
            (MODULE.OfficialLink("reference", short), MODULE.OfficialLink("reference", verified)),
        )
        pages = {
            short: "<title>Special Topic | Unreal Engine 5.7 Documentation</title><main><h1>Special Topic</h1></main>",
            verified: "<title>Special Topic | Unreal Engine 5.8 Documentation</title><main><h1>Special Topic</h1></main>",
        }

        def fetch(url: str):
            return INGEST.FetchResult(url, url, "fetched", 200, pages[url], None, "fixture", "")

        report = INGEST.select_companions(
            INGEST.DiscoveryReport(SCOPE["seed_url"], "5.8", (source,), {"Basics": 1}, {"ingested": 1}, ()),
            scope,
            fetch,
        )
        companions = [row for row in report.pages if row.scope_reason == "required_prerequisite"]
        self.assertEqual([row.canonical_url for row in companions], [verified])

    def test_invalid_candidate_overlap_keeps_a_gap_for_its_unvalidated_topic(self):
        topics = ("alpha", "beta")
        scope = dict(SCOPE, required_companion_topics=list(topics))
        valid = "https://dev.epicgames.com/documentation/en-us/unreal-engine/valid-alpha"
        invalid = "https://dev.epicgames.com/documentation/en-us/unreal-engine/invalid-alpha-beta"
        source = INGEST.DiscoveryRow(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Dedicated Server Setup", "Basics",
            "taxonomy", None, 0, "ingested", "fixture", "5.8", "fixture", SCOPE["seed_url"], (),
            (MODULE.OfficialLink("alpha", valid), MODULE.OfficialLink("alpha beta", invalid)),
        )
        pages = {
            valid: "<title>Alpha | Unreal Engine 5.8 Documentation</title><main><h1>Alpha</h1></main>",
            invalid: "<title>Alpha Beta | Unreal Engine 5.7 Documentation</title><main><h1>Alpha Beta</h1></main>",
        }

        def fetch(url: str):
            return INGEST.FetchResult(url, url, "fetched", 200, pages[url], None, "fixture", "")

        report = INGEST.select_companions(
            INGEST.DiscoveryReport(SCOPE["seed_url"], "5.8", (source,), {"Basics": 1}, {"ingested": 1}, ()),
            scope,
            fetch,
        )
        gaps = [row for row in report.pages if row.status == "version_mismatch"]
        self.assertEqual(report.missing_companion_topics, ("beta",))
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0].canonical_url, invalid)
        self.assertEqual(gaps[0].companion_topics, topics)

    def test_category_counts_exclude_selected_companions(self):
        scope = dict(SCOPE, required_companion_topics=["ready"])
        target = "https://dev.epicgames.com/documentation/en-us/unreal-engine/ready"
        source = INGEST.DiscoveryRow(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Dedicated Server Setup", "Basics",
            "taxonomy", None, 0, "ingested", "fixture", "5.8", "fixture", SCOPE["seed_url"], (),
            (MODULE.OfficialLink("ready", target),),
        )

        def fetch(url: str):
            return INGEST.FetchResult(url, url, "fetched", 200, fixture("dedicated-server.html"), None, "fixture", "")

        report = INGEST.select_companions(
            INGEST.DiscoveryReport(SCOPE["seed_url"], "5.8", (source,), {"Basics": 1}, {"ingested": 1}, ()),
            scope,
            fetch,
        )
        self.assertEqual(report.category_counts["Basics"], 1)

    def test_explicit_companions_and_existing_annotations_cover_topics_exactly_once(self):
        existing_rationale = "Use the accepted taxonomy tutorial for dedicated-server setup."
        explicit_rationale = "Use the bounded UE 5.8 Common User page for Lyra login and sessions."
        explicit_url = (
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/"
            "common-user-plugin-in-unreal-engine-for-lyra-sample-game"
        )
        handbook = "wiki/unreal-engine/ue58-dedicated-server-handbook.md"
        sessions = "wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md"
        scope = dict(
            SCOPE,
            required_companion_topics=["dedicated server setup", "Common User"],
            required_topic_annotations=[{
                "topic": "dedicated server setup",
                "canonical_url": DEDICATED_SERVER_URL,
                "rationale": existing_rationale,
                "wiki_consumers": [handbook],
            }],
            explicit_companions=[{
                "topic": "Common User",
                "canonical_url": explicit_url,
                "rationale": explicit_rationale,
                "wiki_consumers": [sessions],
            }],
        )
        source = INGEST.DiscoveryRow(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Dedicated Server Setup", "Basics",
            "taxonomy", None, 0, "ingested", "fixture", "5.8", "fixture",
            SCOPE["seed_url"], (), (),
        )

        def fetch(url: str):
            html = (
                "<title>Common User | Unreal Engine 5.8 Documentation</title>"
                "<main><h1>Common User</h1></main>"
            )
            return INGEST.FetchResult(url, url, "fetched", 200, html, None, "fixture", "")

        report = INGEST.select_companions(
            INGEST.DiscoveryReport(
                SCOPE["seed_url"], "5.8", (source,), {"Basics": 1}, {"ingested": 1}, (),
            ),
            scope,
            fetch,
        )
        urls = [row.canonical_url for row in report.pages]
        self.assertIn(explicit_url, urls)
        annotated = next(row for row in report.pages if row.canonical_url == DEDICATED_SERVER_URL)
        explicit = next(row for row in report.pages if row.canonical_url == explicit_url)

        self.assertEqual(len(urls), len(set(urls)))
        self.assertEqual(report.missing_companion_topics, ())
        self.assertEqual(annotated.scope_reason, "taxonomy")
        self.assertEqual(annotated.companion_topics, ("dedicated server setup",))
        self.assertIn(existing_rationale, annotated.status_reason)
        self.assertEqual(annotated.wiki_consumers, (handbook,))
        self.assertEqual(explicit.scope_reason, "explicit_companion")
        self.assertEqual(explicit.companion_topics, ("Common User",))
        self.assertIn(explicit_rationale, explicit.status_reason)
        self.assertEqual(explicit.wiki_consumers, (sessions,))

    def test_explicit_companion_wins_when_the_same_url_is_also_a_one_hop_candidate(self):
        topic = "Networking Insights"
        target = (
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/"
            "networking-insights-in-unreal-engine"
        )
        testing = "wiki/unreal-engine/ue58-network-testing-debugging-profiling.md"
        scope = dict(
            SCOPE,
            required_companion_topics=[topic],
            required_topic_annotations=[],
            explicit_companions=[{
                "topic": topic,
                "canonical_url": target,
                "rationale": "Use the direct UE 5.8 profiling source.",
                "wiki_consumers": [testing],
            }],
        )
        source = replace(
            accepted_row(),
            outgoing_links=(MODULE.OfficialLink(topic, target),),
        )

        def fetch(url: str):
            html = (
                "<title>Networking Insights | Unreal Engine 5.8 Documentation</title>"
                "<main><h1>Networking Insights</h1></main>"
            )
            return INGEST.FetchResult(url, url, "fetched", 200, html, None, "fixture", "")

        report = INGEST.select_companions(
            INGEST.DiscoveryReport(
                SCOPE["seed_url"], "5.8", (source,), {"Basics": 1}, {"ingested": 1}, (),
            ),
            scope,
            fetch,
        )
        rows = [row for row in report.pages if row.canonical_url == target]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].scope_reason, "explicit_companion")
        self.assertEqual(rows[0].wiki_consumers, (testing,))

    def test_live_scope_declares_reviewable_explicit_companion_decisions(self):
        self.assertIn("required_topic_annotations", SCOPE)
        self.assertIn("explicit_companions", SCOPE)
        self.assertEqual(
            set(SCOPE["required_topic_consumers"]),
            {"Lyra for engine source builds", "build targets", "command-line arguments"},
        )
        for routes in SCOPE["required_topic_consumers"].values():
            self.assertIn("wiki/unreal-engine/ue58-build-cook-package-run.md", routes)
        annotations = SCOPE["required_topic_annotations"]
        explicit = SCOPE["explicit_companions"]
        self.assertEqual([entry["topic"] for entry in annotations], ["dedicated server setup"])
        self.assertEqual(
            {entry["topic"] for entry in explicit},
            {
                "Unreal Engine source access and source builds",
                "cooking and packaging",
                "Common User",
                "Online Services",
                "Epic Online Services with Lyra",
                "Remote Procedure Calls",
                "Networked Movement in Character Movement Component",
                "Actor Relevancy",
                "Networking Insights",
            },
        )
        self.assertEqual(len({entry["canonical_url"] for entry in explicit}), 9)
        for entry in annotations + explicit:
            self.assertTrue(entry["rationale"].strip())
            self.assertTrue(entry["wiki_consumers"])

        exclusions = SCOPE["unrecoverable_prerequisite_exclusions"]
        self.assertEqual(len(exclusions), 1)
        self.assertEqual(exclusions[0]["href"], "/documentation/404")
        self.assertIn("Character Movement Component", exclusions[0]["topic"])
        self.assertTrue(exclusions[0]["rationale"].strip())
        self.assertNotIn(
            "character-movement-component-in-unreal-engine",
            json.dumps(SCOPE),
        )

    def test_corrected_live_sources_discover_as_explicit_ue58_companions(self):
        topics = (
            "Remote Procedure Calls",
            "Networked Movement in Character Movement Component",
            "Actor Relevancy",
            "Networking Insights",
        )
        scope = dict(
            SCOPE,
            required_companion_topics=list(topics),
            required_topic_annotations=[],
            explicit_companions=[
                entry for entry in SCOPE["explicit_companions"] if entry["topic"] in topics
            ],
        )
        source = accepted_row()

        def fetch(url: str):
            title = url.rsplit("/", 1)[-1].replace("-", " ").title()
            html = (
                f"<title>{title} | Unreal Engine 5.8 Documentation</title>"
                f"<main><h1>{title}</h1></main>"
            )
            return INGEST.FetchResult(url, url, "fetched", 200, html, None, "fixture", "")

        report = INGEST.select_companions(
            INGEST.DiscoveryReport(
                SCOPE["seed_url"], "5.8", (source,), {"Basics": 1}, {"ingested": 1}, (),
            ),
            scope,
            fetch,
        )
        corrected = [row for row in report.pages if row.companion_topic in topics]
        self.assertEqual({row.companion_topic for row in corrected}, set(topics))
        self.assertTrue(all(row.status == "ingested" for row in corrected))
        self.assertTrue(all(row.scope_reason == "explicit_companion" for row in corrected))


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

    def test_rejects_literal_and_percent_encoded_dot_segments(self):
        for path in ("../api/example", "%2E%2E/api/example"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    MODULE.canonicalize_epic_url(
                        "https://dev.epicgames.com/documentation/en-us/unreal-engine/" + path
                    )


class TaxonomyTests(unittest.TestCase):
    def test_extracts_official_links_from_epic_directory_cards(self):
        taxonomy = MODULE.extract_taxonomy(
            "<main><h2>Basics</h2><block-dir-item-md "
            "href='https://dev.epicgames.com/documentation/unreal-engine/networking-basics'>"
            "</block-dir-item-md></main>",
            SCOPE["seed_url"],
            ("Basics",),
        )
        self.assertEqual(
            taxonomy,
            {"Basics": (
                "https://dev.epicgames.com/documentation/en-us/unreal-engine/networking-basics",
            )},
        )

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

    def test_extracts_an_official_link_nested_in_its_category_heading(self):
        taxonomy = MODULE.extract_taxonomy(
            "<main><h2><a href='/documentation/en-us/unreal-engine/networking-basics'>"
            "Basics</a></h2></main>",
            SCOPE["seed_url"],
            ("Basics",),
        )
        self.assertEqual(
            taxonomy,
            {
                "Basics": (
                    "https://dev.epicgames.com/documentation/en-us/unreal-engine/"
                    "networking-basics",
                )
            },
        )

    def test_excludes_post_article_table_of_contents_links_from_the_last_category(self):
        card = "https://dev.epicgames.com/documentation/en-us/unreal-engine/networking-basics"
        taxonomy = MODULE.extract_taxonomy(
            "<main><article><h2>Basics</h2>"
            f"<a href='{card}'>Networking Basics</a></article>"
            f"<table-of-contents><a href='{SCOPE['seed_url']}#basics'>Basics</a>"
            "</table-of-contents></main>",
            SCOPE["seed_url"],
            ("Basics",),
        )
        self.assertEqual(taxonomy, {"Basics": (card,)})


class SlugTests(unittest.TestCase):
    def test_returns_final_canonical_kebab_case_path_component(self):
        self.assertEqual(
            MODULE.slug_from_url(
                "https://dev.epicgames.com/documentation/unreal-engine/"
                "dedicated-server-setup/"
            ),
            "dedicated-server-setup",
        )

    def test_rejects_invalid_slugs(self):
        for url in (
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/",
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/Not-Kebab",
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/" + "a" * 101,
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    MODULE.slug_from_url(url)


class ExtractionTests(unittest.TestCase):
    def test_extracts_dedicated_server_article_from_main_content(self):
        page = MODULE.extract_page(
            fixture("dedicated-server.html"),
            "https://dev.epicgames.com/documentation/unreal-engine/dedicated-server-setup",
        )
        self.assertEqual(
            page.canonical_url,
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/dedicated-server-setup",
        )
        self.assertEqual(page.ue_version, "5.8")
        self.assertIn("title:", page.version_evidence)
        self.assertEqual(page.headings, ("Dedicated Server Setup", "Overview", "Tutorial", "Build", "Cook", "Test"))
        self.assertIn("7777", " ".join(page.paragraphs))
        self.assertEqual(len(page.code_blocks), 2)
        self.assertIn("MyGameServer", page.code_blocks[0])
        self.assertIn("127.0.0.1:7777", page.code_blocks[1])
        self.assertEqual(
            {link.url for link in page.official_links},
            {
                "https://dev.epicgames.com/documentation/en-us/unreal-engine/"
                "downloading-unreal-engine-source-code",
                "https://dev.epicgames.com/documentation/en-us/unreal-engine/"
                "lyra-sample-game-in-unreal-engine",
            },
        )
        self.assertEqual(
            page.content_sha256,
            hashlib.sha256(
                "\n".join(
                    f"{kind}:{text}"
                    for kind, text in (
                        ("heading", "Dedicated Server Setup"),
                        ("heading", "Overview"),
                        ("paragraph", "A dedicated server listens on port 7777."),
                        ("heading", "Tutorial"),
                        ("paragraph", "Build the engine from source before following this tutorial."),
                        ("heading", "Build"),
                        ("paragraph", "Create a Server build target for your game."),
                        ("heading", "Cook"),
                        ("paragraph", "Cook and package the server content."),
                        ("heading", "Test"),
                        ("paragraph", "Run a server and then connect a client."),
                        ("code", "MyGameServer -log -port=7777"),
                        ("code", "MyGame 127.0.0.1:7777 -game"),
                    )
                ).encode("utf-8")
            ).hexdigest(),
        )

    def test_extracts_visible_feature_labels_and_version_selector(self):
        page = MODULE.extract_page(
            fixture("iris.html"),
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/iris-replication-system",
        )
        self.assertEqual(page.ue_version, "5.8")
        self.assertIn("version selector:", page.version_evidence)
        self.assertEqual(page.feature_labels, ("Experimental", "Use caution when shipping"))
        self.assertIn("opt-in", " ".join(page.paragraphs))
        self.assertIn("separate", " ".join(page.paragraphs))
        self.assertEqual(
            page.official_links[0].url,
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/replication-graph",
        )

    def test_reports_no_ue58_evidence_for_a_version_mismatch(self):
        page = MODULE.extract_page(
            fixture("version-mismatch.html"),
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/example",
        )
        self.assertIsNone(page.ue_version)
        self.assertEqual(page.version_evidence, "")

    def test_accepts_exact_version_from_structured_metadata(self):
        page = MODULE.extract_page(
            "<title>Example</title><meta name='ue:version' content='5.8'>"
            "<main><h1>Example</h1></main>",
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/example",
        )
        self.assertEqual(page.ue_version, "5.8")
        self.assertEqual(page.version_evidence, "structured metadata: 5.8")

    def test_preserves_a_pre_block_when_it_contains_nested_code(self):
        page = MODULE.extract_page(
            "<main><pre>before <code>command</code> after</pre></main>",
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/example",
        )
        self.assertEqual(page.code_blocks, ("before command after",))

    def test_prefers_official_raw_code_and_preserves_ini_sections_and_comments(self):
        expected = "[Core.Log]\n; Keep this comment\nLogNet=Verbose"
        page = MODULE.extract_page(
            "<main><pre id='code-block-0'><code>visual fallback</code></pre>"
            "<textarea id='raw-code-0' class='visually-hidden'>"
            f"{expected}</textarea></main>",
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/example",
        )

        self.assertEqual(page.code_blocks, (expected,))

    def test_preserves_line_breaks_in_multiline_pre_commands(self):
        expected = "Server.exe -log\nClient.exe 127.0.0.1:7777 -game"
        page = MODULE.extract_page(
            f"<main><pre>{expected}</pre></main>",
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/example",
        )

        self.assertEqual(page.code_blocks, (expected,))

    def test_does_not_treat_script_text_as_a_feature_label(self):
        page = MODULE.extract_page(
            "<main><script>Experimental</script><p>Visible content.</p></main>",
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/example",
        )
        self.assertEqual(page.feature_labels, ())

    def test_does_not_treat_style_text_as_a_feature_label(self):
        page = MODULE.extract_page(
            "<main><style>.badge::after { content: 'Experimental'; }</style>"
            "<p>Visible content.</p></main>",
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/example",
        )
        self.assertEqual(page.feature_labels, ())

    def test_excludes_non_rendered_text_from_an_open_paragraph(self):
        page = MODULE.extract_page(
            "<main><p>Visible <script>Experimental</script>"
            "<style>.badge { color: red; }</style>content.</p></main>",
            "https://dev.epicgames.com/documentation/en-us/unreal-engine/example",
        )
        self.assertEqual(page.paragraphs, ("Visible content.",))

    def test_excludes_chrome_subtrees_inside_main_from_content_and_hash(self):
        clean = MODULE.extract_page(
            "<title>Example | Unreal Engine 5.8 Documentation</title><main>"
            "<h1>Example</h1><p>Retained article text.</p></main>", DEDICATED_SERVER_URL,
        )
        page = MODULE.extract_page(
            "<title>Example | Unreal Engine 5.8 Documentation</title><main>"
            "<aside data-testid='cookie-consent'><h2>Cookie settings</h2><p>Cookie body.</p><pre>cookie-code</pre></aside>"
            "<div class='account-feedback locale-selector'><h2>Account</h2><p>Account body.</p><pre>account-code</pre></div>"
            "<h1>Example</h1><p>Retained article text.</p></main>", DEDICATED_SERVER_URL,
        )
        self.assertEqual(page.headings, clean.headings)
        self.assertEqual(page.paragraphs, clean.paragraphs)
        self.assertEqual(page.code_blocks, ())
        self.assertEqual(page.content_sha256, clean.content_sha256)

    def test_excludes_marker_chrome_on_any_element_type(self):
        page = MODULE.extract_page(
            "<title>Example | Unreal Engine 5.8 Documentation</title><main>"
            "<section id='locale-picker'><h2>Locale</h2><p>Hidden locale text.</p></section>"
            "<dialog data-testid='feedback-modal'><h2>Feedback</h2><pre>hidden-feedback</pre></dialog>"
            "<epic-chrome class='cookie-banner'><h2>Cookies</h2><p>Hidden cookie text.</p></epic-chrome>"
            "<h1>Example</h1><p>Retained article text.</p></main>", DEDICATED_SERVER_URL,
        )
        self.assertEqual(page.headings, ("Example",))
        self.assertEqual(page.paragraphs, ("Retained article text.",))
        self.assertEqual(page.code_blocks, ())

    def test_uses_only_visible_time_for_published_date(self):
        page = MODULE.extract_page(
            "<title>Example | Unreal Engine 5.8 Documentation</title>"
            "<meta name='datePublished' content='1999-01-01'>"
            "<script type='application/ld+json'>{\"datePublished\": \"2000-01-01\"}</script>"
            "<time datetime='2001-01-01'></time><main><h1>Example</h1>"
            "<time datetime='2026-07-17'>July 17, 2026</time></main>", DEDICATED_SERVER_URL,
        )
        self.assertEqual(page.published, "July 17, 2026")

    def test_uses_visible_time_text_when_datetime_is_absent(self):
        page = MODULE.extract_page(
            "<title>Example | Unreal Engine 5.8 Documentation</title><main><h1>Example</h1>"
            "<time datetime='not-a-date'>July 17, 2026</time></main>", DEDICATED_SERVER_URL,
        )
        self.assertEqual(page.published, "July 17, 2026")

    def test_treats_a_visible_non_date_time_as_unknown(self):
        page = MODULE.extract_page(
            "<title>Example | Unreal Engine 5.8 Documentation</title><main><h1>Example</h1>"
            "<time datetime='2026-07-17'>Updated recently</time></main>", DEDICATED_SERVER_URL,
        )
        self.assertEqual(page.published, "")

    def test_extracts_warning_facts_from_visible_source_content(self):
        page = MODULE.extract_page(
            "<title>Warnings | Unreal Engine 5.8 Documentation</title><main><h1>Warnings</h1>"
            "<p>Windows is the only supported platform.</p><p>This feature is opt-in.</p>"
            "<p>Clients and servers must use compatible builds.</p><p>Experimental: use caution when shipping.</p>"
            "</main>", DEDICATED_SERVER_URL,
        )
        self.assertEqual(
            page.warning_facts,
            ("platform: windows: only", "opt-in", "compatibility", "Experimental", "Use caution when shipping"),
        )

    def test_retains_platform_warning_polarity_and_qualifiers(self):
        page = MODULE.extract_page(
            "<title>Warnings | Unreal Engine 5.8 Documentation</title><main><h1>Warnings</h1>"
            "<p>Linux is not supported.</p><p>Runs on Windows.</p>"
            "<p>Android is supported only when a compatible SDK is installed.</p></main>", DEDICATED_SERVER_URL,
        )
        self.assertEqual(
            page.warning_facts,
            ("platform: linux: unsupported", "platform: windows: runs-on", "platform: android: conditional"),
        )


class CurationSafetyTests(unittest.TestCase):
    def test_requires_constraints_for_every_extracted_warning_and_rejects_contradiction(self):
        page = MODULE.ExtractedPage(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Warnings | Unreal Engine 5.8 Documentation",
            "5.8", "fixture", "", ("Warnings", "Build"), (), (), (), ("Experimental",), "fixture",
            ("platform: windows: supported", "opt-in", "compatibility", "Experimental"),
        )
        for constraints in (
            ("Windows is supported.",),
            ("Windows is unsupported; the feature is opt-in, compatible builds are required, and it is experimental.",),
        ):
            with self.subTest(constraints=constraints):
                curation = MODULE.CurationRecord(
                    DEDICATED_SERVER_URL, (MODULE.CuratedSection("Build", ("Apply the reviewed deployment policy.",)),),
                    (), constraints, (),
                )
                with self.assertRaisesRegex(ValueError, "constraints (?:must preserve|contradict)"):
                    MODULE.render_raw_record(accepted_row(), page, curation, "2026-07-17")

    def test_accepts_constraints_that_cover_every_extracted_warning(self):
        page = MODULE.ExtractedPage(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Warnings | Unreal Engine 5.8 Documentation",
            "5.8", "fixture", "", ("Warnings", "Build"), (), (), (), ("Experimental",), "fixture",
            ("platform: windows: only", "opt-in", "compatibility", "Experimental"),
        )
        curation = MODULE.CurationRecord(
            DEDICATED_SERVER_URL, (MODULE.CuratedSection("Build", ("Apply the reviewed deployment policy.",)),), (),
            ("Windows is the only supported platform.", "This workflow is opt-in.", "Use compatible client and server builds.", "Treat it as experimental."), (),
        )
        self.assertIn("only supported", MODULE.render_raw_record(accepted_row(), page, curation, "2026-07-17"))

    def test_rejects_platform_polarity_reversal_and_missing_qualifier(self):
        page = MODULE.ExtractedPage(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Warnings | Unreal Engine 5.8 Documentation",
            "5.8", "fixture", "", ("Warnings", "Build"), (), (), (), (), "fixture",
            ("platform: linux: unsupported", "platform: windows: runs-on"),
        )
        for constraints in (("Linux is supported.", "Runs on Windows."), ("Linux is not supported.", "Windows is supported.")):
            with self.subTest(constraints=constraints):
                curation = MODULE.CurationRecord(
                    DEDICATED_SERVER_URL, (MODULE.CuratedSection("Build", ("Apply the reviewed deployment policy.",)),),
                    (), constraints, (),
                )
                with self.assertRaisesRegex(ValueError, "constraints (?:must preserve|contradict)"):
                    MODULE.render_raw_record(accepted_row(), page, curation, "2026-07-17")

    def test_rejects_unsafe_or_empty_command_fences(self):
        page = MODULE.ExtractedPage(
            DEDICATED_SERVER_URL, DEDICATED_SERVER_URL, "Example | Unreal Engine 5.8 Documentation",
            "5.8", "fixture", "", ("Example", "Build"), (), ("command", ""), (), (), "fixture",
        )
        for language, text in (("shell\n```\ninjected", "command"), ("shell fence", "command"), ("", "command"), ("shell", "")):
            with self.subTest(language=language, text=text):
                curation = MODULE.CurationRecord(
                    DEDICATED_SERVER_URL, (MODULE.CuratedSection("Build", ("A reviewed note.",)),),
                    (MODULE.CuratedCommand("Run", language, text),), (), (),
                )
                with self.assertRaisesRegex(ValueError, "commands"):
                    MODULE.render_raw_record(accepted_row(), page, curation, "2026-07-17")
