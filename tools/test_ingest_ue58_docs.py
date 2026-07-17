import importlib.util
import hashlib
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

    def test_rejects_literal_and_percent_encoded_dot_segments(self):
        for path in ("../api/example", "%2E%2E/api/example"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    MODULE.canonicalize_epic_url(
                        "https://dev.epicgames.com/documentation/en-us/unreal-engine/" + path
                    )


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
