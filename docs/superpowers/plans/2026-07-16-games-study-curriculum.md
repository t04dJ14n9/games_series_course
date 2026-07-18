# GAMES Study Curriculum Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Expand the existing backend-to-game-engine wiki article into an exact eighteen-week, evidence-gated curriculum linked to the complete course archive, assignments, *Game Engine Architecture*, Zotero, and Lyra.

**Architecture:** Keep the existing article because the new material has the same thesis. Add a deterministic structural test before editing, then replace its phase summary with a precise weekly plan and append consumption, progress, specialization, and capstone protocols. Update the wiki index and append-only log, then run link/index/Raw-reference lint.

**Tech Stack:** Markdown, Python unittest, Karpathy LLM wiki conventions, local Zotero collections, Unreal/Lyra documentation.

## Global Constraints

- Do not modify any existing file under `raw/`.
- Keep wiki content at one topic level: `wiki/games-courses/<article>.md`.
- Use only relative Markdown links inside wiki files.
- Preserve all sixteen course manifests in the article's Raw field.
- Use released deck numbering when a preliminary course outline conflicts with actual files.
- Keep macOS portable evidence separate from native NVIDIA/CUDA/Unity/Qt/legacy-x86 evidence.
- Do not copy textbook or lecture prose; synthesize reading guidance and short chapter/deck titles only.
- Treat a week as complete only when its observable exit artifact exists.

---

### Task 1: Add a curriculum structure test

**Files:**
- Create: `tools/test_games_study_plan.py`
- Modify in Task 2: `wiki/games-courses/backend-to-game-engine-learning-path.md`

**Interfaces:**
- The test consumes the Markdown article and produces deterministic assertions only.

- [ ] **Step 1: Write the failing structural test**

```python
class GamesStudyPlanTests(unittest.TestCase):
    def setUp(self):
        self.text = ARTICLE.read_text(encoding="utf-8")

    def test_has_each_week_exactly_once(self):
        headings = re.findall(r"^### Week (\d+):", self.text, re.M)
        self.assertEqual(headings, [str(number) for number in range(1, 19)])

    def test_has_all_milestones_and_week_contract_fields(self):
        for milestone in ("M0", "M1", "M2", "M3", "M4", "M5", "M6"):
            self.assertIn(milestone, self.text)
        for field in (
            "Exact readings", "Assignment and Lyra exercise",
            "Backend translation", "Exit artifact"
        ):
            self.assertEqual(self.text.count(f"**{field}:**"), 18)

    def test_raw_field_references_all_courses(self):
        raw_line = next(line for line in self.text.splitlines() if line.startswith("> Raw:"))
        for course in COURSE_IDS:
            self.assertIn(f"games{course}-official-course-materials.md", raw_line)
```

- [ ] **Step 2: Run the test and require failure on the current summary article**

Run: `python3 -m unittest tools/test_games_study_plan.py -v`

Expected: FAIL because the article lacks exact Week 1-18 sections and nine Raw manifests.

### Task 2: Write the exact eighteen-week curriculum

**Files:**
- Modify: `wiki/games-courses/backend-to-game-engine-learning-path.md`

- [ ] Expand the Sources and Raw fields to the complete GAMES family without machine-specific paths. List *Game Engine Architecture* in Sources as a Zotero companion, but do not add a Raw link to the private textbook bytes.
- [ ] Preserve the mental-model translation table and add the weekly 9-12-hour allocation.
- [ ] Add Week 1 through Week 18 sections. Every section must contain exact deck/textbook readings, a named assignment plus Lyra task, one backend-translation question, and one exit artifact.
- [ ] Map *Game Engine Architecture* Volume I chapters 1-10 and Volume II chapters 11-18 only where they reinforce the week's course concept.
- [ ] Add M0-M6 acceptance gates, a weekly evidence-note template, Zotero navigation rules, a missed-week recovery policy, and the final capstone rubric.
- [ ] Add post-core specialization semesters for networking, physics, characters, rendering, asset/world pipelines, imaging, and research discipline.
- [ ] Run `python3 -m unittest tools/test_games_study_plan.py -v`; require all tests PASS.

### Task 3: Update and lint the Karpathy wiki

**Files:**
- Modify: `wiki/index.md`
- Modify: `wiki/log.md`

- [ ] Update only the learning-path index row summary and date to describe the detailed eighteen-week evidence-gated route.
- [ ] Append an ingest entry:

```markdown
## [2026-07-16] ingest | Backend to Game-Backend Learning Path
```

- [ ] Run deterministic checks for index coverage, internal links, Raw references, See Also links, and heading fragments.
- [ ] Fix deterministic issues, report heuristic issues, then append the exact lint result:

```markdown
## [2026-07-16] lint | 0 issues found, 0 auto-fixed
```

- [ ] Run `python3 -m unittest tools/test_games_study_plan.py -v` and the repository's existing wiki/publication checks.
- [ ] Commit the article, structural test, index, and log without raw bytes or local paths.
