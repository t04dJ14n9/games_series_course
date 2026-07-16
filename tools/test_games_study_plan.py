from __future__ import annotations

import re
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
ARTICLE = (
    REPOSITORY_ROOT
    / "wiki"
    / "games-courses"
    / "backend-to-game-engine-learning-path.md"
)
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

    def test_each_week_has_a_nine_to_twelve_hour_budget(self) -> None:
        sections = self.week_sections()
        self.assertEqual(set(sections), set(range(1, 19)))
        for number, section in sections.items():
            with self.subTest(week=number):
                match = re.search(
                    r"\*\*Time budget:\*\*.*?\bTotal: ([0-9]+(?:\.[0-9]+)?)h\b",
                    section,
                )
                self.assertIsNotNone(match)
                total = float(match.group(1))
                self.assertGreaterEqual(total, 9.0)
                self.assertLessEqual(total, 12.0)

    def test_has_all_milestone_acceptance_gates(self) -> None:
        for milestone in range(7):
            with self.subTest(milestone=milestone):
                self.assertRegex(
                    self.text,
                    re.compile(
                        rf"^### M{milestone} — .+ acceptance gate$",
                        re.MULTILINE,
                    ),
                )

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

        for specialization in (
            "Networked gameplay/backend",
            "Physics and simulation",
            "Character systems",
            "Rendering and GPU platform",
            "Geometry and world/asset tooling",
            "Computational imaging",
            "Research discipline",
        ):
            with self.subTest(specialization=specialization):
                self.assertIn(specialization, self.text)

    def test_raw_field_references_all_courses_and_only_public_manifests(self) -> None:
        raw_line = next(
            line for line in self.text.splitlines() if line.startswith("> Raw:")
        )
        for course in COURSE_IDS:
            with self.subTest(course=course):
                filename = f"games{course}-official-course-materials.md"
                self.assertEqual(raw_line.count(filename), 1)
                self.assertTrue(
                    (REPOSITORY_ROOT / "raw" / "games-courses" / filename).is_file()
                )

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


if __name__ == "__main__":
    unittest.main()
