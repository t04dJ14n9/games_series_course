from __future__ import annotations

import re
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
ARTICLE = (
    REPOSITORY_ROOT
    / "wiki"
    / "games-courses"
    / "backend-to-game-engine-learning-path.md"
)
INDEX = REPOSITORY_ROOT / "wiki" / "index.md"
LOG = REPOSITORY_ROOT / "wiki" / "log.md"
COURSE_IDS = (
    "001",
    "002",
    "003",
    "101",
    "102",
    "103",
    "104",
    "105",
    "106",
    "201",
    "202",
    "203",
    "204",
    "301",
    "302",
    "401",
)
WEEK_FIELDS = (
    "Exact readings",
    "Assignment and Lyra exercise",
    "Backend translation",
    "Exit artifact",
)
EXPECTED_WEEKS = {
    1: {
        "files": (
            "GAMES002-Lecture01-Introduction.pdf",
            "GAMES002-Lecture01-linux+shell.pptx",
            "GAMES002-Lecture04-Git+GitHub.pptx",
            "GAMES002-Lecture05-编译工具和包管理环境.pptx",
            "GAMES002-Lecture06-代码编译器与笔记软件的使用技巧.pptx",
        ),
        "gea": "*Game Engine Architecture* Volume I §§1.5–1.6 and §§2.1–2.3.",
        "assignment": (
            "GAMES002 HW1 file automation",
            "inventory the server, client, game, and editor targets",
            "primary module rules",
        ),
        "backend": ("deployable artifact", "readiness probe", "reproducible production image"),
        "exit": ("version-pinned build/run/debug runbook", "target matrix"),
    },
    2: {
        "files": (
            "GAMES001-Lecture01.pptx",
            "GAMES001-Lecture04.pdf",
            "GAMES101_Lecture_02.pdf",
        ),
        "gea": "*Game Engine Architecture* Volume I §§5.2–5.5 and §5.7.",
        "assignment": (
            "GAMES101 HW0 transformation warm-up",
            "Lyra movement or targeting code",
            "world/local transforms",
        ),
        "backend": ("coordinate frame", "handedness", "timestamp"),
        "exit": ("coordinate-contract sheet", "executable transform invariant"),
    },
    3: {
        "files": (
            "GAMES101_Lecture_03.pdf",
            "GAMES101_Lecture_04.pdf",
            "GAMES101_Lecture_04_supp.pdf",
            "GAMES101_Lecture_05.pdf",
        ),
        "gea": "*Game Engine Architecture* Volume II §§11.3–11.4.",
        "assignment": (
            "GAMES101 HW1 model/view/projection matrices",
            "Trace one gameplay position from authoritative world state",
            "camera, clip, and screen transforms",
        ),
        "backend": ("source-of-truth state", "presentation-only read models"),
        "exit": ("one-vertex world→view→clip→screen trace", "perspective-divide"),
    },
    4: {
        "files": (
            "GAMES101_Lecture_06.pdf",
            "GAMES101_Lecture_07.pdf",
            "GAMES101_Lecture_08.pdf",
            "GAMES101_Lecture_09.pdf",
        ),
        "gea": "*Game Engine Architecture* Volume II §11.5 and §§12.4–12.5.",
        "assignment": (
            "GAMES101 HW2 rasterization/z-buffer",
            "HW3 shader pipeline",
            "dedicated-server target",
        ),
        "backend": ("submission order", "explicit concurrency policy"),
        "exit": ("raster/depth/shading invariant report", "headless-server cut-line"),
    },
    5: {
        "files": (
            "GAMES101_Lecture_10.pdf",
            "GAMES101_Lecture_11.pdf",
            "GAMES101_Lecture_12.pdf",
            "GAMES102-13_TriangularMeshes.pdf",
            "GAMES102-19_Simplification.pdf",
        ),
        "gea": "*Game Engine Architecture* Volume I §§7.1–7.2 and Volume II §11.6.",
        "assignment": (
            "GAMES002 HW3 mesh simplification",
            "GAMES102 HW9 QEM simplification",
            "Trace Asset Manager, cook, and runtime resource use",
        ),
        "backend": ("schema migration", "invalidates a cooked artifact"),
        "exit": (
            "source-asset→import→validate→cook→package→load",
            "rollback policy",
        ),
    },
    6: {
        "files": (
            "GAMES101_Lecture_13.pdf",
            "GAMES101_Lecture_14.pdf",
            "GAMES101_Lecture_15.pdf",
            "GAMES101_Lecture_16.pdf",
        ),
        "gea": "*Game Engine Architecture* Volume II §14.3.",
        "assignment": (
            "GAMES101 HW5 intersections and HW6 BVH",
            "ranged-weapon target gathering and hit confirmation",
            "server validation and authoritative damage",
        ),
        "backend": ("Who owns a spatial index", "false positives or false negatives"),
        "exit": (
            "BVH-versus-brute-force benchmark",
            "authoritative hit-query sequence diagram",
        ),
    },
    7: {
        "files": ("GAMES101_Lecture_21.pdf", "GAMES101_Lecture_22.pdf"),
        "gea": "*Game Engine Architecture* Volume I §§8.1–8.6.",
        "assignment": (
            "GAMES101 HW8 mass-spring rope",
            "Identify game, physics, animation, and network timelines",
            "server FPS/tick reporting",
        ),
        "backend": ("tick not a cron job", "never block the hot loop"),
        "exit": ("fixed-step stability report", "server tick budget"),
    },
    8: {
        "files": (
            "GAMES104_Lecture01.pdf",
            "GAMES104_Lecture02.pdf",
            "GAMES104_Lecture03.pdf",
        ),
        "gea": (
            "*Game Engine Architecture* Volume I §1.5 and §6.1, "
            "and Volume II §§16.1–16.3."
        ),
        "assignment": (
            "GAMES104 PA01 Build and Run Pilot Engine",
            "process → GameInstance → World → GameMode/GameState → Experience loading "
            "→ waiting-player spawn",
        ),
        "backend": (
            "process-, world-, connection-, player-, and pawn-scoped objects",
            "request, transaction, and session scopes",
        ),
        "exit": (
            "startup, experience activation, player admission, travel, and shutdown "
            "sequence diagram",
        ),
    },
    9: {
        "files": ("GAMES104_Lecture13.pdf", "GAMES104_Lecture14.pdf"),
        "gea": (
            "*Game Engine Architecture* Volume I §6.5 and §§7.1–7.2, "
            "and Volume II §16.4."
        ),
        "assignment": (
            "GAMES104 PA04 Tool Chains",
            "Experience data asset → Asset Manager → Game Feature activation → actions",
        ),
        "backend": ("compatibility checks, rollout boundaries, and rollback points",),
        "exit": (
            "content-build and feature-activation pipeline",
            "runtime data-contract table",
        ),
    },
    10: {
        "files": (
            "GAMES104_Lecture15.pdf",
            "GAMES104_Lecture16.pdf",
            "GAMES104_Lecture17.pdf",
        ),
        "gea": (
            "*Game Engine Architecture* Volume II §§17.1–17.2, §17.5, §17.8, "
            "and §17.10."
        ),
        "assignment": (
            "GAMES101 final authoritative server-state visualizer",
            "connection → PlayerController/PlayerState → Pawn initialization → "
            "gameplay-ready → death → respawn",
        ),
        "backend": (
            "actor, component, PlayerState, world subsystem, match service, "
            "or external durable service",
        ),
        "exit": ("gameplay ownership/lifetime map", "component contract for one ability"),
    },
    11: {
        "files": ("GAMES104_Lecture18.pdf", "GAMES104_Lecture19.pdf"),
        "gea": (
            "*Game Engine Architecture* Volume I §§8.4–8.5 and Volume II §17.5, "
            "§17.8, and §17.10. Treat the textbook as engine context, not as a "
            "networking-transport textbook."
        ),
        "assignment": (
            "Network Contract ADR",
            "local prediction, target data or RPC, server validation, authoritative "
            "mutation, replication, correction, and presentation",
        ),
        "backend": ("retry and idempotency", "packet loss"),
        "exit": (
            "action sequence diagram",
            "owner, direction, reliability, ordering, relevancy",
        ),
    },
    12: {
        "files": ("GAMES104_Lecture20.pdf", "lec1-physics.pdf", "lec1-taichi.pdf"),
        "gea": (
            "*Game Engine Architecture* Volume I §3.3, §4.3, §§4.5–4.8, skim "
            "§§4.9–4.10, and Volume II §17.7."
        ),
        "assignment": (
            "GAMES201 HW0 Taichi warm-up",
            "dependency DAG for one Lyra gameplay update",
            "do not move Actor/UObject mutation off-thread",
        ),
        "backend": ("task graph add beyond a worker pool", "cache locality"),
        "exit": (
            "job DAG, race analysis, ownership rules",
            "deliberately failing ordering or data-race test",
        ),
    },
    13: {
        "files": (
            "GAMES103-01-intro.pptx",
            "GAMES103-03-rigid.pptx",
            "GAMES103-04-rigidcontact.pptx",
            "GAMES103-02-math.pptx",
        ),
        "gea": (
            "*Game Engine Architecture* Volume II §§14.1–14.2 and §§14.4–14.5."
        ),
        "assignment": (
            "GAMES103 Lab 1 Angry Bunny",
            "CharacterMovement or other physics state",
            "replication boundaries in Lyra",
        ),
        "backend": ("replaying input sufficient", "replicate or snapshot state"),
        "exit": (
            "integrator/contact report",
            "authoritative-versus-derived physics-state list",
        ),
    },
    14: {
        "files": ("GAMES103-09-collision.pptx", "GAMES103-06-constraints.pptx"),
        "gea": "*Game Engine Architecture* Volume II §14.3 and §§14.5–14.6.",
        "assignment": (
            "GAMES104 PA03 Animation and Physics",
            "Classify Lyra weapon traces",
            "authoritative, validated, replicated-derived, predicted, or cosmetic",
        ),
        "backend": ("tolerance, rewind window, ownership check", "anti-replay rule"),
        "exit": (
            "collision-authority matrix",
            "deliberately failing hit-validation test",
        ),
    },
    15: {
        "files": (
            "GAMES104_Lecture08.pdf",
            "GAMES104_Lecture09.pdf",
            "01---Introduction.pdf",
            "03---Forward-and-Backward-Kinematics.pdf",
            "05---Data-driven-Animation.pdf",
            "07---Skinning.pdf",
        ),
        "gea": (
            "*Game Engine Architecture* Volume II §§13.2–13.6 and §§13.9–13.10, "
            "with §§13.11–13.12 as a skim."
        ),
        "assignment": (
            "GAMES105 Lab 1 forward/inverse kinematics",
            "Ability System Component owned by PlayerState",
            "replaceable Pawn avatar",
        ),
        "backend": ("account, match player, current life/avatar", "survives reconnect or respawn"),
        "exit": (
            "character-state lifetime/replication table",
            "animation-state diagram",
        ),
    },
    16: {
        "files": (
            "GAMES106-01.pdf",
            "GAMES106-02.pdf",
            "GAMES106-03.pdf",
            "GAMES106-04.pdf",
        ),
        "gea": "*Game Engine Architecture* Volume I §4.11 and Volume II §11.4.",
        "assignment": (
            "GAMES106 HW0 Vulkan triangle",
            "HW1 GLTF animation/PBR",
            "Compare Lyra server/client targets and module dependencies",
        ),
        "backend": ("validation-clean MoltenVK run prove", "dedicated server avoid"),
        "exit": (
            "Vulkan→MoltenVK→Metal concept map",
            "server-rendering dependency cut-line",
        ),
    },
    17: {
        "files": (
            "GAMES106-06.pdf",
            "GAMES106-07.pdf",
            "GAMES106-10.pdf",
            "GAMES106-11.pdf",
            "GAMES106-12.pdf",
            "GAMES106-08.pdf",
            "GAMES106-09.pdf",
            "GAMES202_Lecture_01.pdf",
            "GAMES202_Lecture_02.pdf",
            "GAMES202_Lecture_14.pdf",
        ),
        "gea": (
            "*Game Engine Architecture* Volume I §2.3 and §10.8, and Volume II "
            "§§11.5–11.6."
        ),
        "assignment": (
            "GAMES106 HW3 attribute-aware QEM",
            "GAMES202 HW0 Blinn–Phong",
            "Define Lyra actor relevancy and update priorities",
        ),
        "backend": (
            "tick spikes, replication bytes, actor counts, relevancy",
            "capacity-planning signals",
        ),
        "exit": ("tick p50/p95/p99/max", "LOD/relevancy policy"),
    },
    18: {
        "files": (
            "GAMES104_Lecture18.pdf",
            "GAMES104_Lecture19.pdf",
            "GAMES104_Lecture20.pdf",
            "week_4.pdf",
        ),
        "gea": (
            "*Game Engine Architecture* Volume I §§10.1 and 10.8 and Volume II §17.10."
        ),
        "assignment": (
            "Authoritative Lyra Vertical Slice",
            "one dedicated server and two local clients",
            "predicted action with server validation and correction",
        ),
        "backend": ("identity, matchmaking, fleet allocation", "anti-cheat services"),
        "exit": (
            "complete capstone evidence pack",
            "explicit score against the rubric",
            "`[source-only]` cannot pass M6",
        ),
    },
}
MILESTONE_WEEKS = {
    "M0": (1, "Reproducible environment"),
    "M1": (7, "Real-time foundations"),
    "M2": (9, "Engine lifecycle and content"),
    "M3": (12, "Gameplay authority, networking, and jobs"),
    "M4": (15, "Physics and character authority"),
    "M5": (17, "Graphics platform and performance literacy"),
    "M6": (18, "Authoritative Lyra vertical-slice"),
}
SPECIALIZATIONS = (
    "Networked gameplay/backend",
    "Physics and simulation",
    "Character systems",
    "Rendering and GPU platform",
    "Geometry and world/asset tooling",
    "Computational imaging",
    "Research discipline",
)
CONTRACT_TEST_METHODS = (
    "test_has_each_week_exactly_once",
    "test_each_week_has_contract_fields_once",
    "test_each_week_matches_declared_contract",
    "test_each_week_has_a_nine_to_twelve_hour_budget",
    "test_has_all_milestone_acceptance_gates",
    "test_has_consumption_recovery_specialization_and_capstone_protocols",
    "test_raw_field_references_all_courses_and_only_public_manifests",
    "test_textbook_is_a_zotero_companion_without_private_links",
    "test_wiki_publication_entries_are_exact",
)


class InMemoryArticle:
    def __init__(self, text: str, parent: Path):
        self.text = text
        self.parent = parent

    def read_text(self, encoding: str) -> str:
        del encoding
        return self.text


class GamesStudyPlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.text = ARTICLE.read_text(encoding="utf-8")

    def week_sections(self) -> dict[int, str]:
        matches = list(re.finditer(r"^### Week (\d+):", self.text, re.MULTILINE))
        sections: dict[int, str] = {}
        for index, match in enumerate(matches):
            end = matches[index + 1].start() if index + 1 < len(matches) else len(self.text)
            sections[int(match.group(1))] = self.text[match.start() : end]
        return sections

    def field_value(self, section: str, field: str) -> str:
        values = re.findall(
            rf"^\*\*{re.escape(field)}:\*\* (.+)$",
            section,
            re.MULTILINE,
        )
        self.assertEqual(len(values), 1, f"expected one {field!r} field")
        return values[0]

    def run_contract_against(self, text: str) -> unittest.TestResult:
        suite = unittest.TestSuite(
            GamesStudyPlanTests(method_name)
            for method_name in CONTRACT_TEST_METHODS
        )
        result = unittest.TestResult()
        with mock.patch.object(
            sys.modules[__name__],
            "ARTICLE",
            InMemoryArticle(text, ARTICLE.parent),
        ):
            suite.run(result)
        return result

    def failed_contract_methods(
        self,
        result: unittest.TestResult,
    ) -> set[str]:
        return {
            test.id().split(" ", 1)[0].rsplit(".", 1)[-1]
            for test, _traceback in result.failures
        }

    def test_contract_harness_accepts_current_article(self) -> None:
        result = self.run_contract_against(self.text)
        self.assertEqual(result.testsRun, len(CONTRACT_TEST_METHODS))
        self.assertEqual(result.errors, [])
        self.assertEqual(result.failures, [])
        self.assertTrue(result.wasSuccessful())

    def test_rejects_placeholder_week_contract_bodies(self) -> None:
        placeholder = re.sub(
            rf"^(\*\*(?:{'|'.join(WEEK_FIELDS)}):\*\*).*$",
            r"\1 placeholder",
            self.text,
            flags=re.MULTILINE,
        )
        result = self.run_contract_against(placeholder)
        self.assertEqual(result.errors, [])
        self.assertEqual(
            self.failed_contract_methods(result),
            {"test_each_week_matches_declared_contract"},
        )
        self.assertFalse(
            result.wasSuccessful(),
            "the curriculum contract accepted placeholder weekly content",
        )

    def test_rejects_time_components_that_do_not_sum_to_total(self) -> None:
        inconsistent = self.text.replace(
            "**Time budget:** GAMES 2h;",
            "**Time budget:** GAMES 8h;",
            1,
        )
        result = self.run_contract_against(inconsistent)
        self.assertEqual(result.errors, [])
        self.assertEqual(
            self.failed_contract_methods(result),
            {"test_each_week_has_a_nine_to_twelve_hour_budget"},
        )
        self.assertFalse(
            result.wasSuccessful(),
            "the curriculum contract accepted inconsistent time arithmetic",
        )

    def test_has_each_week_exactly_once(self) -> None:
        headings = re.findall(r"^### Week (\d+):", self.text, re.MULTILINE)
        self.assertEqual(headings, [str(number) for number in range(1, 19)])

    def test_each_week_has_contract_fields_once(self) -> None:
        sections = self.week_sections()
        self.assertEqual(set(sections), set(range(1, 19)))
        for number, section in sections.items():
            with self.subTest(week=number):
                for field in WEEK_FIELDS:
                    self.assertEqual(section.count(f"**{field}:**"), 1)

    def test_each_week_matches_declared_contract(self) -> None:
        sections = self.week_sections()
        self.assertEqual(set(sections), set(EXPECTED_WEEKS))
        for number, expected in EXPECTED_WEEKS.items():
            section = sections[number]
            with self.subTest(week=number):
                readings = self.field_value(section, "Exact readings")
                filenames = tuple(
                    re.findall(r"`([^`]+\.(?:pdf|pptx|docx))`", readings)
                )
                self.assertEqual(filenames, expected["files"])

                marker = "*Game Engine Architecture*"
                self.assertEqual(readings.count(marker), 1)
                self.assertEqual(marker + readings.partition(marker)[2], expected["gea"])

                for field, contract_key in (
                    ("Assignment and Lyra exercise", "assignment"),
                    ("Backend translation", "backend"),
                    ("Exit artifact", "exit"),
                ):
                    value = self.field_value(section, field)
                    for anchor in expected[contract_key]:
                        self.assertEqual(
                            value.count(anchor),
                            1,
                            f"Week {number} {field} is missing exact anchor {anchor!r}",
                        )

    def test_each_week_has_a_nine_to_twelve_hour_budget(self) -> None:
        sections = self.week_sections()
        self.assertEqual(set(sections), set(range(1, 19)))
        for number, section in sections.items():
            with self.subTest(week=number):
                match = re.search(
                    r"^\*\*Time budget:\*\* (.+)\. Total: "
                    r"([0-9]+(?:\.[0-9]+)?)h$",
                    section,
                    re.MULTILINE,
                )
                self.assertIsNotNone(match)
                components = match.group(1).split("; ")
                component_hours: list[Decimal] = []
                for component in components:
                    component_match = re.fullmatch(
                        r".+ ([0-9]+(?:\.[0-9]+)?)h",
                        component,
                    )
                    self.assertIsNotNone(
                        component_match,
                        f"Week {number} has an invalid time component: {component!r}",
                    )
                    component_hours.append(Decimal(component_match.group(1)))

                total = Decimal(match.group(2))
                self.assertEqual(sum(component_hours, Decimal()), total)
                self.assertGreaterEqual(total, Decimal("9"))
                self.assertLessEqual(total, Decimal("12"))

    def test_has_all_milestone_acceptance_gates(self) -> None:
        week_markers = {
            int(week): milestone
            for week, milestone in re.findall(
                r"^### Week (\d+): .+ \((M\d)\)$",
                self.text,
                re.MULTILINE,
            )
        }
        self.assertEqual(
            week_markers,
            {
                week: milestone
                for milestone, (week, _title) in MILESTONE_WEEKS.items()
            },
        )

        gate_headings = re.findall(
            r"^### (M\d) — (.+) acceptance gate$",
            self.text,
            re.MULTILINE,
        )
        self.assertEqual(
            gate_headings,
            [
                (milestone, title)
                for milestone, (_week, title) in MILESTONE_WEEKS.items()
            ],
        )
        for index, (milestone, (week, _title)) in enumerate(
            MILESTONE_WEEKS.items()
        ):
            gate_start = self.text.index(f"### {milestone} —")
            next_start = (
                self.text.index(f"### M{index + 1} —")
                if index < len(MILESTONE_WEEKS) - 1
                else self.text.index("## Weekly Evidence Note Template")
            )
            gate = self.text[gate_start:next_start]
            self.assertEqual(gate.count(f"End of Week {week}."), 1)

    def test_has_consumption_recovery_specialization_and_capstone_protocols(self) -> None:
        required_headings = (
            "## Weekly Evidence Note Template",
            "## Zotero Navigation",
            "## Missed-Week Recovery",
            "## Follow-on Specialization Semesters",
            "## M6 Capstone Rubric",
        )
        for heading in required_headings:
            with self.subTest(heading=heading):
                self.assertIn(heading, self.text)

        specialization_section = self.text[
            self.text.index("## Follow-on Specialization Semesters") :
            self.text.index("## M6 Capstone Rubric")
        ]
        specializations = tuple(
            re.findall(
                r"^\d+\. \*\*(.+?) — [^*]+\*\*",
                specialization_section,
                re.MULTILINE,
            )
        )
        self.assertEqual(specializations, SPECIALIZATIONS)

    def test_raw_field_references_all_courses_and_only_public_manifests(self) -> None:
        raw_line = next(
            line for line in self.text.splitlines() if line.startswith("> Raw:")
        )
        expected_targets = tuple(
            f"../../raw/games-courses/games{course}-official-course-materials.md"
            for course in COURSE_IDS
        )
        targets = tuple(re.findall(r"\]\(([^)]+)\)", raw_line))
        self.assertEqual(targets, expected_targets)

        for course, target in zip(COURSE_IDS, targets, strict=True):
            with self.subTest(course=course):
                filename = f"games{course}-official-course-materials.md"
                self.assertEqual(raw_line.count(filename), 1)
                self.assertEqual(Path(target).name, filename)
                self.assertTrue((ARTICLE.parent / target).resolve().is_file())

        self.assertNotIn("game-engine-architecture", raw_line.casefold())
        self.assertNotIn("lyra", raw_line.casefold())

    def test_textbook_is_a_zotero_companion_without_private_links(self) -> None:
        sources_line = next(
            line for line in self.text.splitlines() if line.startswith("> Sources:")
        )
        self.assertIn(
            "Game Engine Architecture, 2026 Volume I: Foundations and Core Engine Systems",
            sources_line,
        )
        self.assertIn(
            "Game Engine Architecture, 2026 Volume II: Graphics, Motion, and Sound",
            sources_line,
        )
        self.assertIn("Zotero companion", sources_line)

        forbidden = (
            "/Users/",
            "file://",
            "LYRA_DEDICATED_SERVER_GUIDE.md",
            "LyraStarterGame/",
        )
        for value in forbidden:
            with self.subTest(value=value):
                self.assertNotIn(value, self.text)

    def test_wiki_publication_entries_are_exact(self) -> None:
        expected_index_row = (
            "| [Backend to Game-Backend Learning Path]"
            "(games-courses/backend-to-game-engine-learning-path.md) "
            "| A detailed 18-week, evidence-gated route from backend systems to "
            "authoritative Lyra servers, paired with a comprehensive UE 5.8 "
            "dedicated-server companion route. | 2026-07-17 |"
        )
        index_rows = [
            line
            for line in INDEX.read_text(encoding="utf-8").splitlines()
            if "(games-courses/backend-to-game-engine-learning-path.md)" in line
        ]
        self.assertEqual(index_rows, [expected_index_row])

        historical_log_entry = (
            "\n## [2026-07-16] ingest | Backend to Game-Backend Learning Path\n"
            "\n"
            "## [2026-07-16] lint | 0 issues found, 0 auto-fixed\n"
        )
        expected_log_suffix = (
            "\n## [2026-07-17] ingest | UE 5.8 Dedicated-Server Handbook\n"
            "- Added: Build, Cook, Package, and Run\n"
            "- Added: Authority, Replication, RPCs, Ownership, and Movement\n"
            "- Added: Iris and Replication Graph\n"
            "- Added: Sessions, EOS, Common User, and Lyra\n"
            "- Added: Testing, Network Emulation, Debugging, and Profiling\n"
            "- Added: Deployment, Operations, Replays, and Security\n"
            "- Updated: Backend to Game-Backend Learning Path\n"
            "- Updated: GAMES104 Game-Engine Study Guide\n"
            "\n"
            "## [2026-07-17] lint | 0 issues found, 0 auto-fixed\n"
        )
        log_text = LOG.read_text(encoding="utf-8")
        self.assertIn(historical_log_entry, log_text)
        self.assertTrue(
            log_text.endswith(expected_log_suffix),
            "wiki/log.md does not end with the exact curriculum ingest/lint entries",
        )

    def test_publishes_the_complete_ue58_documentation_route(self) -> None:
        heading = "## UE 5.8 Dedicated-Server Documentation Route"
        self.assertEqual(self.text.count(heading), 1)
        targets = (
            "../unreal-engine/ue58-dedicated-server-handbook.md",
            "../unreal-engine/ue58-build-cook-package-run.md",
            "../unreal-engine/ue58-authority-replication-rpcs.md",
            "../unreal-engine/ue58-sessions-eos-common-user-lyra.md",
            "../unreal-engine/ue58-network-testing-debugging-profiling.md",
            "../unreal-engine/ue58-iris-and-replication-graph.md",
            "../unreal-engine/ue58-deployment-operations-replays-security.md",
        )
        positions = [self.text.find(f"]({target})") for target in targets]
        self.assertTrue(all(position >= 0 for position in positions), positions)
        self.assertEqual(positions, sorted(positions))


if __name__ == "__main__":
    unittest.main()
