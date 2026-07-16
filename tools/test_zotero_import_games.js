"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const importer = require("./zotero_import_games.js");

const SHA_A = "a".repeat(64);
const SHA_B = "b".repeat(64);
const SHA_C = "c".repeat(64);
const SAFE_CANARY_SHA = "ed47457b007068147f8cf2c7511a2876e6cb3798294296e5436838c941b9f0d8";
const ROOT_NAME = "Graphics & Games";

function makeRecord(sha256 = SHA_A, overrides = {}) {
  return {
    sha256,
    relative_path: `raw/games-courses/assets/games101/${sha256.slice(0, 8)}.pdf`,
    alternate_paths: [],
    course: "GAMES101",
    content_kind: "lecture",
    sequence: 1,
    title: `GAMES101 Lecture ${sha256.slice(0, 1).toUpperCase()}`,
    mime_type: "application/pdf",
    size_bytes: 123,
    source_url: "https://example.invalid/lecture.pdf",
    existing_zotero_key: null,
    ...overrides,
  };
}

function makeCatalog(documents) {
  return {
    schema_version: 1,
    summary: { unique_documents: documents.length },
    documents,
  };
}

function cloneJSON(value) {
  return JSON.parse(JSON.stringify(value));
}

function makeMock(options = {}) {
  const libraryID = 1;
  const db = {
    collections: [],
    items: [],
    nextCollectionID: 100,
    nextItemID: 1000,
  };
  const mutations = {
    collectionSaves: 0,
    itemSaves: 0,
    imports: [],
    prefSets: [],
    prefClears: [],
    prefOperations: [],
  };
  const progressWrites = [];
  let persistedProgress = null;
  let failImportedMetadataSave = Boolean(options.failImportedMetadataSaveOnce);

  class MockCollection {
    constructor(name = "") {
      this.id = null;
      this.key = null;
      this.libraryID = libraryID;
      this.name = name;
      this.parentID = null;
      this.deleted = false;
    }

    async saveTx(saveOptions) {
      assert.deepEqual(saveOptions, { skipSelect: true });
      if (!this.id) {
        this.id = db.nextCollectionID++;
        this.key = `C${this.id}`;
        db.collections.push(this);
      }
      mutations.collectionSaves += 1;
      return this.id;
    }
  }

  class MockItem {
    constructor(itemType = "attachment") {
      this.id = null;
      this.key = null;
      this.libraryID = libraryID;
      this.itemType = itemType;
      this.deleted = false;
      this.parentItemID = false;
      this.attachmentLinkMode = "imported_file";
      this.fields = new Map();
      this.tags = new Set();
      this.collections = new Set();
      this.note = "";
      this.parentKey = false;
      this.filePath = "/zotero/storage/new/document.pdf";
      this.failNextSave = false;
    }

    isAttachment() {
      return this.itemType === "attachment";
    }

    isNote() {
      return this.itemType === "note";
    }

    setField(field, value) {
      this.fields.set(field, value);
    }

    getField(field) {
      return this.fields.get(field) || "";
    }

    addTag(tag) {
      this.tags.add(tag);
    }

    hasTag(tag) {
      return this.tags.has(tag);
    }

    getTags() {
      return [...this.tags].map((tag) => ({ tag }));
    }

    addToCollection(collectionID) {
      this.collections.add(collectionID);
    }

    setCollections(collectionIDs) {
      this.collections = new Set(collectionIDs);
    }

    setNote(html) {
      this.note = html;
    }

    async getFilePathAsync() {
      return this.filePath;
    }

    async saveTx(saveOptions) {
      assert.deepEqual(saveOptions, { skipSelect: true });
      if (this.failNextSave) {
        this.failNextSave = false;
        throw new Error("forced metadata save failure");
      }
      if (!this.id) {
        this.id = db.nextItemID++;
        this.key = `I${this.id}`;
        db.items.push(this);
      }
      mutations.itemSaves += 1;
      return this.id;
    }
  }

  function addCollection(name, parentID = null, collectionOptions = {}) {
    const collection = new MockCollection(name);
    collection.id = db.nextCollectionID++;
    collection.key = collectionOptions.key || `C${collection.id}`;
    collection.parentID = parentID;
    collection.deleted = Boolean(collectionOptions.deleted);
    db.collections.push(collection);
    return collection;
  }

  function addItem(itemOptions = {}) {
    const item = new MockItem(itemOptions.itemType || "attachment");
    item.id = db.nextItemID++;
    item.key = itemOptions.key || `I${item.id}`;
    item.deleted = Boolean(itemOptions.deleted);
    item.parentItemID = itemOptions.parentItemID || false;
    item.parentKey = itemOptions.parentKey || false;
    item.attachmentLinkMode = itemOptions.attachmentLinkMode || "imported_file";
    item.filePath = itemOptions.filePath === undefined
      ? `/zotero/storage/${item.key}/document.pdf`
      : itemOptions.filePath;
    item.failNextSave = Boolean(itemOptions.failNextSave);
    for (const tag of itemOptions.tags || []) item.tags.add(tag);
    for (const collectionID of itemOptions.collections || []) {
      item.collections.add(collectionID);
    }
    db.items.push(item);
    return item;
  }

  if (!options.noRoot) addCollection(ROOT_NAME);
  for (let i = 0; i < (options.extraRoots || 0); i += 1) {
    addCollection(ROOT_NAME);
  }

  const prefDefaults = new Map([
    ["sync.autoSync", options.initialAutoSync === undefined
      ? true
      : options.initialAutoSync],
    ["sync.reminder.autoSync.enabled", true],
    ["sync.reminder.autoSync.lastDisplayed", 0],
  ]);
  const prefValues = new Map([
    ["sync.reminder.autoSync.enabled", "keep-enabled"],
    ["sync.reminder.autoSync.lastDisplayed", 987654321],
  ]);
  const prefUserValues = new Set([
    "sync.reminder.autoSync.enabled",
    "sync.reminder.autoSync.lastDisplayed",
  ]);
  const prefThrowRules = (options.prefThrowRules || []).map((rule) => ({
    ...rule,
    remaining: rule.times === undefined ? 1 : rule.times,
  }));

  function maybeThrowPrefOperation(method, name, value) {
    const rule = prefThrowRules.find(
      (candidate) =>
        candidate.remaining > 0
        && candidate.method === method
        && candidate.name === name
        && (!Object.hasOwn(candidate, "value") || candidate.value === value),
    );
    if (!rule) return;
    rule.remaining -= 1;
    throw new Error(rule.message || `forced ${method} failure for ${name}`);
  }

  function prefSnapshot() {
    const names = [...prefDefaults.keys()];
    return {
      values: Object.fromEntries(
        names.map((name) => [
          name,
          prefValues.has(name) ? prefValues.get(name) : prefDefaults.get(name),
        ]),
      ),
      userValues: [...prefUserValues].sort(),
    };
  }

  const Zotero = {
    Libraries: { userLibraryID: libraryID },
    Attachments: {
      LINK_MODE_IMPORTED_FILE: "imported_file",
      importFromFile: async (importOptions) => {
        mutations.imports.push(importOptions);
        const item = addItem();
        item.setField("title", importOptions.title);
        item.filePath = importOptions.file;
        if (failImportedMetadataSave) {
          failImportedMetadataSave = false;
          item.failNextSave = true;
        }
        return item;
      },
    },
    Collection: MockCollection,
    Item: MockItem,
    Collections: {
      getByLibrary(requestedLibraryID, recursive = false, includeTrashed = false) {
        assert.equal(requestedLibraryID, libraryID);
        assert.equal(recursive, false);
        assert.equal(includeTrashed, true);
        return db.collections.filter(
          (collection) =>
            collection.parentID === null
            && (includeTrashed || !collection.deleted),
        );
      },
      getByParent(parentID, recursive = false, includeTrashed = false) {
        assert.equal(recursive, false);
        assert.equal(includeTrashed, true);
        assert.equal(String(parentID).startsWith("dry:"), false);
        return db.collections.filter(
          (collection) =>
            collection.parentID === parentID
            && (includeTrashed || !collection.deleted),
        );
      },
    },
    Items: {
      async getByLibraryAndKeyAsync(requestedLibraryID, key) {
        assert.equal(requestedLibraryID, libraryID);
        return db.items.find(
          (item) => item.libraryID === requestedLibraryID && item.key === key,
        ) || false;
      },
      async getAsync(ids) {
        const wanted = Array.isArray(ids) ? ids : [ids];
        return db.items.filter((item) => wanted.includes(item.id));
      },
    },
    Search: class MockSearch {
      constructor() {
        this.libraryID = null;
        this.conditions = [];
      }

      addCondition(...condition) {
        this.conditions.push(condition);
      }

      async search() {
        const tagCondition = this.conditions.find(
          ([condition]) => condition === "tag",
        );
        const titleCondition = this.conditions.find(
          ([condition]) => condition === "title",
        );
        const includeDeleted = this.conditions.some(
          ([condition]) => condition === "includeDeleted",
        );
        const tag = tagCondition && tagCondition[2];
        const title = titleCondition && titleCondition[2];
        return db.items
          .filter((item) => item.libraryID === this.libraryID)
          .filter((item) => includeDeleted || !item.deleted)
          .filter((item) => !tag || item.tags.has(tag))
          .filter((item) => !title || item.getField("title") === title)
          .map((item) => item.id);
      }
    },
    Prefs: {
      get(name) {
        return prefValues.has(name) ? prefValues.get(name) : prefDefaults.get(name);
      },
      prefHasUserValue(name) {
        return prefUserValues.has(name);
      },
      set(name, value) {
        mutations.prefSets.push([name, value]);
        mutations.prefOperations.push(["set", name, value]);
        prefValues.set(name, value);
        prefUserValues.add(name);
        // Zotero's auto-sync setter can touch the two reminder preferences.
        if (name === "sync.autoSync" && value === false) {
          prefValues.set("sync.reminder.autoSync.enabled", false);
          prefValues.set("sync.reminder.autoSync.lastDisplayed", Date.now());
          prefUserValues.add("sync.reminder.autoSync.enabled");
          prefUserValues.add("sync.reminder.autoSync.lastDisplayed");
        }
        maybeThrowPrefOperation("set", name, value);
      },
      clear(name) {
        mutations.prefClears.push(name);
        mutations.prefOperations.push(["clear", name]);
        prefValues.delete(name);
        prefUserValues.delete(name);
        maybeThrowPrefOperation("clear", name, undefined);
      },
    },
  };

  return {
    Zotero,
    libraryID,
    db,
    mutations,
    progressWrites,
    addCollection,
    addItem,
    prefSnapshot,
    runOptions(overrides = {}) {
      return {
        Zotero,
        catalog: makeCatalog([makeRecord()]),
        workspaceRoot: "/workspace",
        progressWriter: async (report) => {
          persistedProgress = cloneJSON(report);
          progressWrites.push(cloneJSON(report));
        },
        progressReader: async () => persistedProgress,
        fileExists: async () => true,
        verifyStoredFileHash: async (_item, expectedSha256) => expectedSha256,
        ...overrides,
      };
    },
  };
}

function makeRecordContext(mock, overrides = {}) {
  const root = mock.db.collections.find((collection) => collection.name === ROOT_NAME);
  const curriculum = mock.addCollection("GAMES Series Curriculum", root.id);
  const courseCollection = mock.addCollection("GAMES101", curriculum.id);
  return {
    Zotero: mock.Zotero,
    libraryID: mock.libraryID,
    dryRun: false,
    workspaceRoot: "/workspace",
    courseCollections: { GAMES101: courseCollection },
    fileExists: async () => true,
    verifyStoredFileHash: async (_item, expectedSha256) => expectedSha256,
    ...overrides,
  };
}

test("source exports to CommonJS and a Zotero-style global without Node globals", () => {
  assert.equal(typeof importer.run, "function");
  const sourcePath = path.join(__dirname, "zotero_import_games.js");
  const source = fs.readFileSync(sourcePath, "utf8");
  const sandbox = { globalThis: {} };
  vm.runInNewContext(source, sandbox, { filename: sourcePath });
  assert.equal(typeof sandbox.globalThis.GamesZoteroImporter.run, "function");
});

test("a pristine dry run plans eighteen collections without Zotero mutation", async () => {
  const mock = makeMock();
  const before = cloneJSON(mock.prefSnapshot());
  const report = await importer.run(mock.runOptions({ dryRun: true }));

  assert.equal(report.collections.planned.length, 18);
  assert.equal(report.collections.created.length, 0);
  assert.equal(report.note.action, "planned");
  assert.equal(report.planned.length, 1);
  assert.equal(mock.mutations.collectionSaves, 0);
  assert.equal(mock.mutations.itemSaves, 0);
  assert.equal(mock.mutations.imports.length, 0);
  assert.equal(mock.mutations.prefSets.length, 0);
  assert.deepEqual(mock.prefSnapshot(), before);
});

test("run rejects an absent or ambiguous Graphics & Games root", async () => {
  const absent = makeMock({ noRoot: true });
  await assert.rejects(
    () => importer.run(absent.runOptions({ dryRun: true })),
    /unique Graphics & Games collection.*found 0/i,
  );

  const ambiguous = makeMock({ extraRoots: 1 });
  await assert.rejects(
    () => importer.run(ambiguous.runOptions({ dryRun: true })),
    /unique Graphics & Games collection.*found 2/i,
  );
});

test("an active plus deleted Graphics & Games root is a deleted identity conflict", async () => {
  const mock = makeMock();
  mock.addCollection(ROOT_NAME, null, { deleted: true });
  await assert.rejects(
    () => importer.run(mock.runOptions({ dryRun: true })),
    /deleted Graphics & Games collection/i,
  );
});

test("ensureCollectionPath rejects an ambiguous child collection", async () => {
  const mock = makeMock();
  const root = mock.db.collections[0];
  mock.addCollection("GAMES Series Curriculum", root.id);
  mock.addCollection("GAMES Series Curriculum", root.id);

  await assert.rejects(
    () => importer.ensureCollectionPath(
      {
        Zotero: mock.Zotero,
        libraryID: mock.libraryID,
        dryRun: true,
      },
      [ROOT_NAME, "GAMES Series Curriculum"],
    ),
    /Ambiguous collection GAMES Series Curriculum/,
  );
});

test("ensureCollectionPath rejects a deleted exact-name child", async () => {
  const mock = makeMock();
  const root = mock.db.collections[0];
  mock.addCollection("GAMES Series Curriculum", root.id, { deleted: true });

  await assert.rejects(
    () => importer.ensureCollectionPath(
      {
        Zotero: mock.Zotero,
        libraryID: mock.libraryID,
        dryRun: true,
      },
      [ROOT_NAME, "GAMES Series Curriculum"],
    ),
    /deleted collection GAMES Series Curriculum/i,
  );
});

test("a missing multilevel dry-run path simulates descendants without fake-ID queries", async () => {
  const mock = makeMock();
  const collection = await importer.ensureCollectionPath(
    {
      Zotero: mock.Zotero,
      libraryID: mock.libraryID,
      dryRun: true,
    },
    [ROOT_NAME, "Missing Parent", "Missing Child"],
  );

  assert.match(collection.id, /^dry:/);
  assert.equal(collection.name, "Missing Child");
  assert.equal(mock.mutations.collectionSaves, 0);
});

test("an exact catalog key is preserved and enriched in place", async () => {
  const mock = makeMock();
  const existing = mock.addItem({ key: "EXACT101" });
  const context = makeRecordContext(mock);
  const row = makeRecord(SHA_A, { existing_zotero_key: "EXACT101" });

  const result = await importer.importRecord(context, row);

  assert.equal(result.action, "reused");
  assert.equal(result.itemKey, "EXACT101");
  assert.equal(existing.key, "EXACT101");
  assert.equal(existing.getField("title"), row.title);
  assert.equal(existing.getField("url"), row.source_url);
  assert.equal(existing.hasTag("GAMES Series"), true);
  assert.equal(existing.hasTag("GAMES101"), true);
  assert.equal(existing.hasTag("lecture"), true);
  assert.equal(existing.hasTag(`games-sha256:${SHA_A}`), true);
  assert.equal(existing.collections.has(context.courseCollections.GAMES101.id), true);
  assert.equal(mock.mutations.imports.length, 0);
});

test("a missing catalog-provided Zotero key is a hard failure", async () => {
  const mock = makeMock();
  const context = makeRecordContext(mock);
  await assert.rejects(
    () => importer.importRecord(
      context,
      makeRecord(SHA_A, { existing_zotero_key: "MISSING1" }),
    ),
    /Catalog Zotero key MISSING1 was not found/,
  );
  assert.equal(mock.mutations.imports.length, 0);
});

test("exact-key reuse requires a readable standalone stored attachment", async () => {
  const cases = [
    [{ itemType: "note" }, /not an attachment/i],
    [{ parentKey: "PARENT1" }, /not standalone/i],
    [{ attachmentLinkMode: "linked_file" }, /not a stored attachment/i],
    [{ filePath: false }, /does not have a readable stored file/i],
  ];

  for (const [itemOptions, errorPattern] of cases) {
    const mock = makeMock();
    mock.addItem({ key: "EXACT101", ...itemOptions });
    await assert.rejects(
      () => importer.importRecord(
        makeRecordContext(mock),
        makeRecord(SHA_A, { existing_zotero_key: "EXACT101" }),
      ),
      errorPattern,
    );
    assert.equal(mock.mutations.imports.length, 0);
  }
});

test("a conflicting exact key and SHA-tagged item is a hard failure", async () => {
  const mock = makeMock();
  mock.addItem({ key: "EXACT101" });
  mock.addItem({ tags: [`games-sha256:${SHA_A}`] });
  const context = makeRecordContext(mock);

  await assert.rejects(
    () => importer.importRecord(
      context,
      makeRecord(SHA_A, { existing_zotero_key: "EXACT101" }),
    ),
    /conflicts with games-sha256/,
  );
});

test("an exact-key item carrying a different GAMES hash tag is a hard failure", async () => {
  const mock = makeMock();
  mock.addItem({ key: "EXACT101", tags: [`games-sha256:${SHA_B}`] });
  await assert.rejects(
    () => importer.importRecord(
      makeRecordContext(mock),
      makeRecord(SHA_A, { existing_zotero_key: "EXACT101" }),
    ),
    /conflicting GAMES hash tag/i,
  );
});

test("an ambiguous SHA tag is a hard failure", async () => {
  const mock = makeMock();
  mock.addItem({ tags: [`games-sha256:${SHA_A}`] });
  mock.addItem({ tags: [`games-sha256:${SHA_A}`] });
  const context = makeRecordContext(mock);

  await assert.rejects(
    () => importer.importRecord(context, makeRecord(SHA_A)),
    /Ambiguous games-sha256/,
  );
  assert.equal(mock.mutations.imports.length, 0);
});

test("a wrong-type item owning the exact SHA marker is a hard failure", async () => {
  const mock = makeMock();
  mock.addItem({
    itemType: "note",
    tags: [`games-sha256:${SHA_A}`],
  });
  const context = makeRecordContext(mock);

  await assert.rejects(
    () => importer.importRecord(context, makeRecord(SHA_A)),
    /games-sha256.*not an attachment/i,
  );
  assert.equal(mock.mutations.imports.length, 0);
});

test("trashed key and SHA identities are hard failures", async () => {
  const keyMock = makeMock();
  keyMock.addItem({ key: "TRASHED1", deleted: true });
  await assert.rejects(
    () => importer.importRecord(
      makeRecordContext(keyMock),
      makeRecord(SHA_A, { existing_zotero_key: "TRASHED1" }),
    ),
    /deleted Zotero item TRASHED1/,
  );

  const tagMock = makeMock();
  tagMock.addItem({ tags: [`games-sha256:${SHA_A}`], deleted: true });
  await assert.rejects(
    () => importer.importRecord(makeRecordContext(tagMock), makeRecord(SHA_A)),
    /deleted item.*games-sha256/i,
  );
});

test("a rerun reuses a uniquely SHA-tagged item", async () => {
  const mock = makeMock();
  const existing = mock.addItem({ tags: [`games-sha256:${SHA_A}`] });
  const context = makeRecordContext(mock);

  const first = await importer.importRecord(context, makeRecord(SHA_A));
  const second = await importer.importRecord(context, makeRecord(SHA_A));

  assert.equal(first.action, "reused");
  assert.equal(second.action, "reused");
  assert.equal(first.itemKey, existing.key);
  assert.equal(second.itemKey, existing.key);
  assert.equal(mock.mutations.imports.length, 0);
});

test("a new import copies rather than moves the raw file", async () => {
  const mock = makeMock();
  const context = makeRecordContext(mock);
  const row = makeRecord(SHA_A);

  const result = await importer.importRecord(context, row);
  const options = mock.mutations.imports[0];

  assert.equal(result.action, "created");
  assert.equal(path.isAbsolute(options.file), true);
  assert.equal(options.file, path.join("/workspace", row.relative_path));
  assert.equal(options.moveFile, undefined);
  assert.equal(Object.hasOwn(options, "moveFile"), false);
  assert.equal(options.libraryID, mock.libraryID);
  assert.match(options.title, new RegExp(SHA_A));
  assert.equal(options.contentType, row.mime_type);
  assert.deepEqual(options.collections, [context.courseCollections.GAMES101.id]);
  assert.deepEqual(options.saveOptions, { skipSelect: true });
  const created = mock.db.items.find((item) => item.key === result.itemKey);
  assert.equal(created.getField("title"), row.title);
});

test("dry-run record planning neither imports nor mutates an existing item", async () => {
  const mock = makeMock();
  const existing = mock.addItem({ key: "EXACT101" });
  const context = makeRecordContext(mock, { dryRun: true });
  const result = await importer.importRecord(
    context,
    makeRecord(SHA_A, { existing_zotero_key: "EXACT101" }),
  );

  assert.equal(result.action, "reused");
  assert.equal(existing.tags.size, 0);
  assert.equal(existing.fields.size, 0);
  assert.equal(mock.mutations.itemSaves, 0);
  assert.equal(mock.mutations.imports.length, 0);
});

test("dry-run planning rejects a missing raw source", async () => {
  const mock = makeMock();
  const context = makeRecordContext(mock, {
    dryRun: true,
    fileExists: async () => false,
  });
  await assert.rejects(
    () => importer.importRecord(context, makeRecord(SHA_A)),
    /Raw source file does not exist/,
  );
});

test("run persists progress after every success and caught per-record failure", async () => {
  const mock = makeMock();
  const records = [
    makeRecord(SHA_A, { existing_zotero_key: "MISSING1" }),
    makeRecord(SHA_B),
  ];

  const report = await importer.run(mock.runOptions({
    dryRun: true,
    catalog: makeCatalog(records),
  }));

  assert.equal(report.failed.length, 1);
  assert.equal(typeof report.failed[0].error, "string");
  assert.equal(report.planned.length, 1);
  assert.ok(mock.progressWrites.length >= 3);
  assert.equal(mock.progressWrites[0].processed, 0);
  const processedWrites = mock.progressWrites.filter(
    (progress) => progress.processed > 0,
  );
  assert.equal(processedWrites[0].failed.length, 1);
  assert.equal(processedWrites[0].processed, 1);
  assert.equal(processedWrites[1].processed, 2);
});

test("an injected initial progress-write failure precedes every Zotero mutation", async () => {
  const mock = makeMock();
  await assert.rejects(
    () => importer.run(mock.runOptions({
      dryRun: false,
      progressWriter: async () => {
        throw new Error("INITIAL_JOURNAL_FAILURE");
      },
    })),
    /INITIAL_JOURNAL_FAILURE/,
  );
  assert.equal(mock.mutations.prefOperations.length, 0);
  assert.equal(mock.mutations.collectionSaves, 0);
  assert.equal(mock.mutations.itemSaves, 0);
  assert.equal(mock.mutations.imports.length, 0);
});

test("a missing default progress path fails before every Zotero mutation", async () => {
  const mock = makeMock();
  await assert.rejects(
    () => importer.run({
      Zotero: mock.Zotero,
      catalog: makeCatalog([makeRecord()]),
      workspaceRoot: "/workspace",
      dryRun: false,
      fileExists: async () => true,
    }),
    /progressPath must be a non-empty absolute path/i,
  );
  assert.equal(mock.mutations.prefOperations.length, 0);
  assert.equal(mock.mutations.collectionSaves, 0);
  assert.equal(mock.mutations.itemSaves, 0);
  assert.equal(mock.mutations.imports.length, 0);
});

test("a relative default progress path fails before every Zotero mutation", async () => {
  const mock = makeMock();
  await assert.rejects(
    () => importer.run({
      Zotero: mock.Zotero,
      catalog: makeCatalog([makeRecord()]),
      workspaceRoot: "/workspace",
      progressPath: "tmp/progress.json",
      dryRun: false,
      fileExists: async () => false,
    }),
    /progressPath must be a non-empty absolute path/i,
  );
  assert.equal(mock.mutations.prefOperations.length, 0);
  assert.equal(mock.mutations.collectionSaves, 0);
  assert.equal(mock.mutations.itemSaves, 0);
  assert.equal(mock.mutations.imports.length, 0);
});

test("a post-import save failure resumes the journaled item without recopying", async () => {
  const mock = makeMock({ failImportedMetadataSaveOnce: true });
  const first = await importer.run(mock.runOptions({ dryRun: false }));

  assert.equal(first.failed.length, 1);
  assert.equal(mock.mutations.imports.length, 1);
  assert.equal(first.inflight[SHA_A].phase, "imported");
  assert.match(first.inflight[SHA_A].itemKey, /^I/);

  const second = await importer.run(mock.runOptions({ dryRun: false }));

  assert.equal(second.failed.length, 0);
  assert.equal(second.created.length, 1);
  assert.equal(mock.mutations.imports.length, 1);
  assert.deepEqual(second.inflight, {});
  const resumed = mock.db.items.find(
    (item) => item.key === second.created[0].itemKey,
  );
  assert.equal(resumed.hasTag(`games-sha256:${SHA_A}`), true);
});

test("before-import recovery uses a temporary title only after SHA verification", async () => {
  const temporaryTitle = importer.temporaryTitleForSha(SHA_A);
  const good = makeMock();
  const recovered = good.addItem();
  recovered.setField("title", temporaryTitle);
  const goodContext = makeRecordContext(good, {
    inflight: {
      [SHA_A]: { phase: "before-import", temporaryTitle },
    },
  });
  const result = await importer.importRecord(goodContext, makeRecord(SHA_A));
  assert.equal(result.itemKey, recovered.key);
  assert.equal(good.mutations.imports.length, 0);

  const bad = makeMock();
  const wrong = bad.addItem();
  wrong.setField("title", temporaryTitle);
  const badContext = makeRecordContext(bad, {
    inflight: {
      [SHA_A]: { phase: "before-import", temporaryTitle },
    },
    verifyStoredFileHash: async () => SHA_B,
  });
  await assert.rejects(
    () => importer.importRecord(badContext, makeRecord(SHA_A)),
    /stored-file SHA-256 mismatch/i,
  );
  assert.equal(bad.mutations.imports.length, 0);
});

test("inflight item-key recovery rejects a conflicting existing hash tag", async () => {
  const mock = makeMock();
  const recovered = mock.addItem({ tags: [`games-sha256:${SHA_B}`] });
  const context = makeRecordContext(mock, {
    inflight: {
      [SHA_A]: {
        phase: "imported",
        itemKey: recovered.key,
        temporaryTitle: importer.temporaryTitleForSha(SHA_A),
      },
    },
  });

  await assert.rejects(
    () => importer.importRecord(context, makeRecord(SHA_A)),
    /conflicting GAMES hash tag/i,
  );
  assert.deepEqual(recovered.getTags(), [{ tag: `games-sha256:${SHA_B}` }]);
  assert.equal(mock.mutations.itemSaves, 0);
});

test("temporary-title recovery rejects a conflicting existing hash tag", async () => {
  const temporaryTitle = importer.temporaryTitleForSha(SHA_A);
  const mock = makeMock();
  const recovered = mock.addItem({ tags: [`games-sha256:${SHA_B}`] });
  recovered.setField("title", temporaryTitle);
  const context = makeRecordContext(mock, {
    inflight: {
      [SHA_A]: { phase: "before-import", temporaryTitle },
    },
  });

  await assert.rejects(
    () => importer.importRecord(context, makeRecord(SHA_A)),
    /conflicting GAMES hash tag/i,
  );
  assert.deepEqual(recovered.getTags(), [{ tag: `games-sha256:${SHA_B}` }]);
  assert.equal(mock.mutations.itemSaves, 0);
});

test("canary SHA selection processes only the selected record", async () => {
  const mock = makeMock();
  const records = [
    makeRecord(SHA_A),
    makeRecord(SAFE_CANARY_SHA),
    makeRecord(SHA_C),
  ];
  const report = await importer.run(mock.runOptions({
    dryRun: true,
    catalog: makeCatalog(records),
    onlySha256: SAFE_CANARY_SHA,
  }));

  assert.equal(report.selected, 1);
  assert.equal(report.planned.length, 1);
  assert.equal(report.planned[0].sha256, SAFE_CANARY_SHA);

  await assert.rejects(
    () => importer.run(mock.runOptions({
      dryRun: true,
      catalog: makeCatalog(records),
      onlySha256: "d".repeat(64),
    })),
    /Canary SHA-256 was not found/,
  );
});

test("catalog validation rejects distinct SHA records sharing one existing key", async () => {
  const mock = makeMock();
  mock.addItem({ key: "DUPKEY01" });
  await assert.rejects(
    () => importer.run(mock.runOptions({
      dryRun: true,
      catalog: makeCatalog([
        makeRecord(SHA_A, { existing_zotero_key: "DUPKEY01" }),
        makeRecord(SHA_B, { existing_zotero_key: "DUPKEY01" }),
      ]),
    })),
    /duplicate existing_zotero_key DUPKEY01/i,
  );
  assert.equal(mock.progressWrites.length, 0);
  assert.equal(mock.mutations.itemSaves, 0);
  assert.equal(mock.mutations.collectionSaves, 0);
});

test("the study-index note is created once and then reused", async () => {
  const mock = makeMock();
  const first = await importer.run(mock.runOptions({ dryRun: false }));
  const second = await importer.run(mock.runOptions({ dryRun: false }));
  const notes = mock.db.items.filter((item) => item.isNote());

  assert.equal(first.note.action, "created");
  assert.equal(second.note.action, "reused");
  assert.equal(notes.length, 1);
  assert.match(notes[0].note, /GAMES Series Curriculum/);
  assert.equal(notes[0].hasTag("GAMES Series Study Index"), true);
});

test("reusing the study-index note preserves unrelated collection memberships", async () => {
  const mock = makeMock();
  const extraCollection = mock.addCollection("Unrelated Collection");
  const note = mock.addItem({
    itemType: "note",
    tags: ["GAMES Series Study Index"],
    collections: [extraCollection.id],
  });

  await importer.run(mock.runOptions({ dryRun: false }));

  const indexCollection = mock.db.collections.find(
    (collection) => collection.name === "00 - Study Plan and Index",
  );
  assert.equal(note.collections.has(extraCollection.id), true);
  assert.equal(note.collections.has(indexCollection.id), true);
});

test("deleted or duplicate study-index markers are hard failures", async () => {
  const deleted = makeMock();
  deleted.addItem({
    itemType: "note",
    deleted: true,
    tags: ["GAMES Series Study Index"],
  });
  await assert.rejects(
    () => importer.run(deleted.runOptions({ dryRun: true })),
    /deleted study-index note/i,
  );

  const duplicate = makeMock();
  duplicate.addItem({ itemType: "note", tags: ["GAMES Series Study Index"] });
  duplicate.addItem({ itemType: "note", tags: ["GAMES Series Study Index"] });
  await assert.rejects(
    () => importer.run(duplicate.runOptions({ dryRun: true })),
    /Ambiguous study-index note/i,
  );

  const wrongType = makeMock();
  wrongType.addItem({
    itemType: "attachment",
    tags: ["GAMES Series Study Index"],
  });
  await assert.rejects(
    () => importer.run(wrongType.runOptions({ dryRun: true })),
    /study-index marker.*not a note/i,
  );
});

test("a second dry run after a live import plans zero files", async () => {
  const mock = makeMock();
  await importer.run(mock.runOptions({ dryRun: false }));
  const report = await importer.run(mock.runOptions({ dryRun: true }));
  assert.equal(report.planned.length, 0);
  assert.equal(report.reused.length, 1);
  assert.equal(report.failed.length, 0);
});

test("live batches restore exact sync preference values and user-value state", async () => {
  const mock = makeMock();
  const before = cloneJSON(mock.prefSnapshot());
  await importer.run(mock.runOptions({ dryRun: false }));

  assert.deepEqual(mock.prefSnapshot(), before);
  assert.ok(
    mock.mutations.prefSets.some(
      ([name, value]) => name === "sync.autoSync" && value === false,
    ),
  );
});

test("an initially false auto-sync preference is never toggled or restored", async () => {
  const mock = makeMock({ initialAutoSync: false });
  const before = cloneJSON(mock.prefSnapshot());
  await importer.run(mock.runOptions({ dryRun: false }));

  assert.deepEqual(mock.prefSnapshot(), before);
  assert.deepEqual(mock.mutations.prefOperations, []);
});

test("a throwing auto-sync toggle is restored before surfacing its error", async () => {
  const mock = makeMock({
    prefThrowRules: [{
      method: "set",
      name: "sync.autoSync",
      value: false,
      message: "TOGGLE_FAILURE",
    }],
  });
  const before = cloneJSON(mock.prefSnapshot());

  await assert.rejects(
    () => importer.run(mock.runOptions({ dryRun: false })),
    /TOGGLE_FAILURE/,
  );

  assert.deepEqual(mock.prefSnapshot(), before);
  assert.equal(mock.mutations.collectionSaves, 0);
  assert.equal(mock.mutations.itemSaves, 0);
  assert.equal(mock.mutations.imports.length, 0);
});

test("sync preferences are restored in finally after a top-level failure", async () => {
  const mock = makeMock({ extraRoots: 1 });
  const before = cloneJSON(mock.prefSnapshot());

  await assert.rejects(
    () => importer.run(mock.runOptions({ dryRun: false })),
    /unique Graphics & Games collection/i,
  );

  assert.deepEqual(mock.prefSnapshot(), before);
});

test("a primary importer error survives all partial preference-restore failures", async () => {
  const mock = makeMock({
    extraRoots: 1,
    prefThrowRules: [
      {
        method: "clear",
        name: "sync.autoSync",
        message: "RESTORE_AUTO_FAILURE",
      },
      {
        method: "set",
        name: "sync.reminder.autoSync.enabled",
        value: "keep-enabled",
        message: "RESTORE_ENABLED_FAILURE",
      },
    ],
  });

  let caught;
  try {
    await importer.run(mock.runOptions({ dryRun: false }));
  } catch (error) {
    caught = error;
  }
  assert.ok(caught);
  assert.match(caught.message, /unique Graphics & Games collection/i);
  assert.deepEqual(
    caught.restorationErrors.map((error) => error.message),
    ["RESTORE_AUTO_FAILURE", "RESTORE_ENABLED_FAILURE"],
  );
  assert.deepEqual(
    mock.mutations.prefOperations.map(([method, name]) => [method, name]),
    [
      ["set", "sync.autoSync"],
      ["clear", "sync.autoSync"],
      ["set", "sync.reminder.autoSync.enabled"],
      ["set", "sync.reminder.autoSync.lastDisplayed"],
    ],
  );
});

test("preference restoration failures surface when there is no primary error", async () => {
  const mock = makeMock({
    prefThrowRules: [{
      method: "clear",
      name: "sync.autoSync",
      message: "RESTORE_ONLY_FAILURE",
    }],
  });

  let caught;
  try {
    await importer.run(mock.runOptions({ dryRun: false }));
  } catch (error) {
    caught = error;
  }
  assert.ok(caught);
  assert.match(caught.message, /Failed to restore sync preferences/i);
  assert.deepEqual(
    caught.restorationErrors.map((error) => error.message),
    ["RESTORE_ONLY_FAILURE"],
  );
  assert.deepEqual(
    mock.mutations.prefOperations.map(([method, name]) => [method, name]),
    [
      ["set", "sync.autoSync"],
      ["clear", "sync.autoSync"],
      ["set", "sync.reminder.autoSync.enabled"],
      ["set", "sync.reminder.autoSync.lastDisplayed"],
    ],
  );
});

test("concurrent importer runs are rejected by a process-local lock", async () => {
  const firstMock = makeMock();
  let releaseFirstWrite;
  let announceFirstWrite;
  const firstWriteStarted = new Promise((resolve) => {
    announceFirstWrite = resolve;
  });
  const release = new Promise((resolve) => {
    releaseFirstWrite = resolve;
  });
  const firstRun = importer.run(firstMock.runOptions({
    dryRun: true,
    progressWriter: async () => {
      announceFirstWrite();
      await release;
    },
  }));
  await firstWriteStarted;

  const secondMock = makeMock();
  await assert.rejects(
    () => importer.run(secondMock.runOptions({ dryRun: true })),
    /already running/i,
  );

  releaseFirstWrite();
  await firstRun;
});

test("the run lock survives evaluating the importer source twice", async () => {
  const sourcePath = path.join(__dirname, "zotero_import_games.js");
  const source = fs.readFileSync(sourcePath, "utf8");
  const sandbox = { globalThis: {} };
  vm.runInNewContext(source, sandbox, { filename: sourcePath });
  const firstAPI = sandbox.globalThis.GamesZoteroImporter;
  vm.runInNewContext(source, sandbox, { filename: sourcePath });
  const secondAPI = sandbox.globalThis.GamesZoteroImporter;
  assert.notEqual(firstAPI, secondAPI);

  const firstMock = makeMock();
  let releaseFirstWrite;
  let announceFirstWrite;
  const firstWriteStarted = new Promise((resolve) => {
    announceFirstWrite = resolve;
  });
  const release = new Promise((resolve) => {
    releaseFirstWrite = resolve;
  });
  const firstRun = firstAPI.run(firstMock.runOptions({
    dryRun: true,
    progressWriter: async () => {
      announceFirstWrite();
      await release;
    },
  }));
  await firstWriteStarted;

  const secondMock = makeMock();
  await assert.rejects(
    () => secondAPI.run(secondMock.runOptions({ dryRun: true })),
    /already running/i,
  );

  releaseFirstWrite();
  await firstRun;
});
