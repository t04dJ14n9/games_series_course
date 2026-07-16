# GAMES Zotero Library Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Import every unique valid GAMES PDF, PPTX, and DOCX into an organized, offline Zotero library without duplicating the 22 existing GAMES101 files.

**Architecture:** A deterministic Python catalog validates the immutable raw tree, hashes documents, selects canonical paths, and augments matches from Zotero's read-only local API. A pure-JavaScript importer with an injected Zotero API is unit-tested under Node, then loaded once through Zotero Desktop's Developer JavaScript runner. A separate Python verifier proves collection, hash, and file coverage through the local API.

**Tech Stack:** Python 3.11+ standard library, `pdfinfo`, ZIP validation, SHA-256, Node.js, Zotero 9.0.6 JavaScript API, Zotero local API v3, unittest, JSON.

## Global Constraints

- Treat `raw/` as immutable: never move, rename, delete, or rewrite an archived source.
- Candidate scope is recursively all `.pdf`, `.pptx`, and `.docx` files below `raw/games-courses/assets/`.
- The real catalog must report 333 candidates, 329 valid paths, four invalid paths, fourteen duplicate groups, sixteen redundant copies, and 313 unique documents.
- Use SHA-256 as catalog identity and a `games-sha256:<sha256>` tag as Zotero identity; never deduplicate by title alone.
- Reuse the 22 existing GAMES101 item keys after matching their stored-file SHA-256 values.
- Copy files into Zotero storage; never pass `moveFile` to `Zotero.Attachments.importFromFile()`.
- Never delete or overwrite a Zotero item. Any ambiguous collection, tag, key, or hash match is a hard per-record failure.
- The import must be restartable, write a progress report after every record, and plan zero new imports on a second dry run.
- Never commit raw document bytes, Zotero storage, absolute host paths, or the local import/progress reports.

---

### Task 1: Build the canonical document catalog

**Files:**
- Create: `tools/test_build_games_zotero_catalog.py`
- Create: `tools/build_games_zotero_catalog.py`
- Generate locally: `tmp/games-zotero-catalog.json`

**Interfaces:**
- Produces: `validate_document(path: Path) -> tuple[bool, str | None]`
- Produces: `canonical_score(relative_path: Path) -> tuple[int, int, int, str]`
- Produces: `build_catalog(root: Path, zotero_base_url: str | None = None) -> dict[str, object]`
- Produces CLI: `python3 tools/build_games_zotero_catalog.py --root . --zotero http://127.0.0.1:23119 --out tmp/games-zotero-catalog.json`

- [ ] **Step 1: Write failing fixture-based tests**

```python
class CatalogTests(unittest.TestCase):
    def test_validation_precedes_hash_deduplication(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_fixture(Path(directory))
            catalog = MODULE.build_catalog(root)
        self.assertEqual(catalog["summary"]["candidate_paths"], 5)
        self.assertEqual(catalog["summary"]["valid_paths"], 4)
        self.assertEqual(catalog["summary"]["invalid_paths"], 1)
        self.assertEqual(catalog["summary"]["unique_documents"], 3)
        self.assertEqual(catalog["summary"]["redundant_copies"], 1)

    def test_direct_course_path_beats_repository_duplicate(self):
        documents = fixture_catalog()["documents"]
        duplicate = next(row for row in documents if len(row["alternate_paths"]) == 1)
        self.assertNotIn("/repositories/", duplicate["relative_path"])

    def test_real_archive_contract(self):
        catalog = MODULE.build_catalog(REPOSITORY_ROOT)
        self.assertEqual(
            catalog["summary"],
            {
                "candidate_paths": 333,
                "valid_paths": 329,
                "invalid_paths": 4,
                "duplicate_groups": 14,
                "redundant_copies": 16,
                "unique_documents": 313,
            },
        )
```

- [ ] **Step 2: Run the focused tests and require the missing-module failure**

Run: `python3 -m unittest tools/test_build_games_zotero_catalog.py -v`

Expected: FAIL because `tools/build_games_zotero_catalog.py` does not exist.

- [ ] **Step 3: Implement validation, hashing, canonical selection, and metadata derivation**

```python
DOCUMENT_SUFFIXES = {".pdf", ".pptx", ".docx"}
COURSE_RE = re.compile(r"^games(?P<number>\d{3})$", re.I)

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def validate_document(path: Path) -> tuple[bool, str | None]:
    suffix = path.suffix.casefold()
    if suffix == ".pdf":
        result = subprocess.run(
            ["pdfinfo", str(path)], capture_output=True, text=True, check=False
        )
        return (result.returncode == 0, result.stderr.strip() or None)
    required = {
        ".pptx": "ppt/presentation.xml",
        ".docx": "word/document.xml",
    }[suffix]
    try:
        with zipfile.ZipFile(path) as archive:
            bad = archive.testzip()
            names = set(archive.namelist())
        valid = bad is None and "[Content_Types].xml" in names and required in names
        return (valid, None if valid else f"missing or corrupt {required}")
    except zipfile.BadZipFile as error:
        return (False, str(error))

def canonical_score(relative_path: Path) -> tuple[int, int, int, str]:
    parts = tuple(part.casefold() for part in relative_path.parts)
    if "repositories" in parts:
        tier = 4
    elif "recovered" in parts:
        tier = 3
    elif "recovered-validation" in parts:
        tier = 2
    elif "assignments" in parts:
        tier = 1
    else:
        tier = 0
    normalized = unicodedata.normalize("NFC", relative_path.as_posix()).casefold()
    return (tier, len(parts), len(normalized.encode("utf-8")), normalized)
```

`build_catalog()` must validate before hashing, group valid rows by SHA-256,
choose `min(group, key=canonical_score)`, preserve the other paths in
`alternate_paths`, record all four invalid GAMES203 paths, and derive `course`,
`content_kind`, `sequence`, `title`, `mime_type`, `size_bytes`, and
`source_url`.

- [ ] **Step 4: Run focused and real-archive tests**

Run: `python3 -m unittest tools/test_build_games_zotero_catalog.py -v`

Expected: all tests PASS and the real summary is exactly `333/329/4/14/16/313`.

- [ ] **Step 5: Generate the local catalog with exact Zotero hash matches**

Run:

```bash
python3 tools/build_games_zotero_catalog.py \
  --root . \
  --zotero http://127.0.0.1:23119 \
  --out tmp/games-zotero-catalog.json
```

Expected: `existing_zotero_matches=22`, `new_imports=291`, and no mismatch or ambiguous match.

- [ ] **Step 6: Commit only the builder and tests**

```bash
git add tools/build_games_zotero_catalog.py tools/test_build_games_zotero_catalog.py
git commit -m "feat: catalog GAMES documents for Zotero"
```

### Task 2: Build an idempotent Zotero-side importer

**Files:**
- Create: `tools/test_zotero_import_games.js`
- Create: `tools/zotero_import_games.js`
- Generate locally: `tmp/zotero-games-import-progress.json`

**Interfaces:**
- Produces: `GamesZoteroImporter.ensureCollectionPath(context, names) -> Promise<Collection>`
- Produces: `GamesZoteroImporter.importRecord(context, record) -> Promise<Result>`
- Produces: `GamesZoteroImporter.run(options) -> Promise<Report>`

- [ ] **Step 1: Write Node tests with an in-memory Zotero mock**

```javascript
test("rerun reuses a sha-tagged item", async () => {
  const context = makeContext({ taggedHash: SHA });
  const first = await importer.importRecord(context, record(SHA));
  const second = await importer.importRecord(context, record(SHA));
  assert.equal(first.action, "reused");
  assert.equal(second.action, "reused");
  assert.equal(context.Zotero.Attachments.importFromFile.calls.length, 0);
});

test("new import copies rather than moves the raw file", async () => {
  const context = makeContext();
  await importer.importRecord(context, record(SHA));
  const options = context.Zotero.Attachments.importFromFile.calls[0][0];
  assert.equal(options.moveFile, undefined);
  assert.deepEqual(options.collections, [context.courseCollection.id]);
});

test("ambiguous sha tag is a hard failure", async () => {
  const context = makeContext({ duplicateTaggedHash: SHA });
  await assert.rejects(
    () => importer.importRecord(context, record(SHA)),
    /Ambiguous games-sha256/
  );
});
```

- [ ] **Step 2: Run Node tests and require the missing-module failure**

Run: `node --test tools/test_zotero_import_games.js`

Expected: FAIL because `tools/zotero_import_games.js` does not exist.

- [ ] **Step 3: Implement the injected importer**

```javascript
async function ensureCollectionPath(context, names) {
  let parent = null;
  for (const name of names) {
    const siblings = parent
      ? context.Zotero.Collections.getByParent(parent.id)
      : context.Zotero.Collections.getByLibrary(context.libraryID);
    const matches = siblings.filter(c => !c.deleted && c.name === name);
    if (matches.length > 1) throw new Error(`Ambiguous collection ${name}`);
    let collection = matches[0];
    if (!collection && !context.dryRun) {
      collection = new context.Zotero.Collection();
      collection.libraryID = context.libraryID;
      collection.name = name;
      if (parent) collection.parentID = parent.id;
      await collection.saveTx({ skipSelect: true });
    }
    parent = collection || { id: `dry:${names.join("/")}`, name };
  }
  return parent;
}

function applyMetadata(item, record, collectionID) {
  item.setField("title", record.title);
  if (record.source_url) item.setField("url", record.source_url);
  item.addTag("GAMES Series", 0);
  item.addTag(record.course, 0);
  item.addTag(record.content_kind, 0);
  item.addTag(`games-sha256:${record.sha256}`, 0);
  item.addToCollection(collectionID);
}
```

`importRecord()` must prefer the exact `existing_zotero_key`, then require a
unique SHA tag search, then call `Zotero.Attachments.importFromFile({file,
libraryID, title, contentType, collections, saveOptions:{skipSelect:true}})`.
It must call `applyMetadata()` and `saveTx()` for both imported and reused
attachments. `run()` must create `Graphics & Games/GAMES Series Curriculum`,
`00 - Study Plan and Index`, all sixteen course children, write an index note,
and persist a JSON progress report after every record with created, reused,
planned, and failed arrays.

- [ ] **Step 4: Run importer unit tests**

Run: `node --test tools/test_zotero_import_games.js`

Expected: all tests PASS.

- [ ] **Step 5: Commit importer and tests**

```bash
git add tools/zotero_import_games.js tools/test_zotero_import_games.js
git commit -m "feat: add resumable Zotero GAMES importer"
```

### Task 3: Preflight and execute the Zotero import

**Files:**
- Read: `tmp/games-zotero-catalog.json`
- Write locally: `tmp/zotero-games-import-progress.json`

- [ ] Back up the Zotero database and preferences to a dated local directory before the first write.
- [ ] In Zotero Tools -> Developer -> Run JavaScript, load `tools/zotero_import_games.js` and invoke `GamesZoteroImporter.run()` with `dryRun: true`, the absolute catalog path, workspace root, and progress path.
- [ ] Require the preflight report to plan 291 imports, reuse 22 exact GAMES101 items, create eighteen collections, and report zero failures.
- [ ] Run one new document as a canary. Verify through the local API that it is a stored attachment, its file exists, its tags/collection/source URL are present, and the raw file hash is unchanged.
- [ ] Run the complete import. Poll `tmp/zotero-games-import-progress.json` and provide progress updates at least once per minute.
- [ ] Rerun the same importer in dry-run mode. Require zero planned imports and zero ambiguous matches.

### Task 4: Verify the live Zotero library

**Files:**
- Create: `tools/test_verify_games_zotero.py`
- Create: `tools/verify_games_zotero.py`
- Generate locally: `tmp/games-zotero-verification.json`

**Interfaces:**
- Produces CLI: `python3 tools/verify_games_zotero.py --catalog tmp/games-zotero-catalog.json --out tmp/games-zotero-verification.json`

- [ ] Write failing tests that mock collection/item/file API responses and detect missing collections, duplicate SHA tags, wrong course placement, missing files, hash mismatch, and changed original GAMES101 keys.
- [ ] Run `python3 -m unittest tools/test_verify_games_zotero.py -v` and require the missing-module failure.
- [ ] Implement paginated local-API reads, collection-path reconstruction, attachment file-URL decoding, SHA-256 verification, and exact comparison with the catalog.
- [ ] Run `python3 -m unittest tools/test_verify_games_zotero.py -v` and require all tests to pass.
- [ ] Run the real verifier and require 313/313 hashes, 313 readable stored files, 22/22 preserved GAMES101 keys, eighteen expected collections, and zero errors.
- [ ] Commit verifier and tests only; keep generated reports private.
