(function exposeGamesZoteroImporter(root, factory) {
  "use strict";

  const api = factory(root);
  if (typeof module === "object" && module && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.GamesZoteroImporter = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function buildAPI(root) {
  "use strict";

  const ROOT_COLLECTION = "Graphics & Games";
  const CURRICULUM_COLLECTION = "GAMES Series Curriculum";
  const INDEX_COLLECTION = "00 - Study Plan and Index";
  const INDEX_NOTE_TAG = "GAMES Series Study Index";
  const COURSE_COLLECTIONS = Object.freeze([
    "GAMES001",
    "GAMES002",
    "GAMES003",
    "GAMES101",
    "GAMES102",
    "GAMES103",
    "GAMES104",
    "GAMES105",
    "GAMES106",
    "GAMES201",
    "GAMES202",
    "GAMES203",
    "GAMES204",
    "GAMES301",
    "GAMES302",
    "GAMES401",
  ]);
  const SYNC_PREFS = Object.freeze([
    "sync.autoSync",
    "sync.reminder.autoSync.enabled",
    "sync.reminder.autoSync.lastDisplayed",
  ]);
  const SHA256_PATTERN = /^[0-9a-f]{64}$/;
  const RUN_LOCK_KEY = typeof Symbol === "function" && typeof Symbol.for === "function"
    ? Symbol.for("games-series-course.zotero-importer.run-lock")
    : "__gamesSeriesCourseZoteroImporterRunLock__";

  function nodeRuntime() {
    if (
      typeof module === "object"
      && module
      && module.exports
      && typeof require === "function"
    ) {
      return {
        crypto: require("node:crypto"),
        fs: require("node:fs"),
        path: require("node:path"),
      };
    }
    return null;
  }

  function assertNonEmptyString(value, label) {
    if (typeof value !== "string" || !value.trim()) {
      throw new Error(`${label} must be a non-empty string`);
    }
    return value;
  }

  function normalizeSha256(value, label = "SHA-256") {
    const normalized = assertNonEmptyString(value, label).toLowerCase();
    if (!SHA256_PATTERN.test(normalized)) {
      throw new Error(`${label} must contain exactly 64 hexadecimal characters`);
    }
    return normalized;
  }

  function temporaryTitleForSha(sha256) {
    return `GAMES import pending SHA-256 ${normalizeSha256(sha256)}`;
  }

  function errorText(error) {
    if (error instanceof Error) {
      return `${error.name}: ${error.message}`;
    }
    return String(error);
  }

  function clonePlainObject(value) {
    if (!value || typeof value !== "object" || Array.isArray(value)) return {};
    return JSON.parse(JSON.stringify(value));
  }

  function collectionPathKey(names) {
    return names.join("/");
  }

  function recordCollectionAction(context, action, names, collection) {
    if (!context.collectionActions) return;
    if (!context._collectionActionKeys) context._collectionActionKeys = new Set();
    const path = collectionPathKey(names);
    const key = `${action}:${path}`;
    if (context._collectionActionKeys.has(key)) return;
    context._collectionActionKeys.add(key);
    context.collectionActions[action].push({
      path,
      name: names[names.length - 1],
      id: collection && collection.id ? collection.id : null,
      key: collection && collection.key ? collection.key : null,
    });
  }

  async function ensureCollectionPath(context, names) {
    if (!context || !context.Zotero) throw new Error("context.Zotero is required");
    if (!Number.isInteger(context.libraryID)) {
      throw new Error("context.libraryID must be an integer");
    }
    if (!Array.isArray(names) || names.length === 0) {
      throw new Error("collection path must contain at least one name");
    }
    for (const name of names) assertNonEmptyString(name, "collection name");

    if (!context._collectionCache) context._collectionCache = new Map();
    let parent = null;
    let virtualAncestor = false;
    const walked = [];

    for (const name of names) {
      walked.push(name);
      const path = collectionPathKey(walked);
      const cached = context._collectionCache.get(path);
      if (cached) {
        parent = cached;
        virtualAncestor = Boolean(cached.__gamesDryRunCollection);
        continue;
      }

      let matches = [];
      if (!virtualAncestor) {
        const siblings = parent
          ? context.Zotero.Collections.getByParent(parent.id, false, true)
          : context.Zotero.Collections.getByLibrary(context.libraryID, false, true);
        matches = siblings.filter((collection) => collection.name === name);
      }
      if (matches.length > 1) {
        throw new Error(`Ambiguous collection ${name} at ${path}`);
      }
      if (matches.length === 1 && matches[0].deleted) {
        throw new Error(`Found deleted collection ${name} at ${path}`);
      }

      let collection = matches[0] || null;
      if (!collection) {
        if (context.dryRun) {
          collection = {
            id: `dry:${path}`,
            key: null,
            libraryID: context.libraryID,
            name,
            parentID: parent ? parent.id : null,
            deleted: false,
            __gamesDryRunCollection: true,
          };
          virtualAncestor = true;
          recordCollectionAction(context, "planned", walked, collection);
        } else {
          collection = new context.Zotero.Collection();
          collection.libraryID = context.libraryID;
          collection.name = name;
          if (parent) collection.parentID = parent.id;
          await collection.saveTx({ skipSelect: true });
          virtualAncestor = false;
          recordCollectionAction(context, "created", walked, collection);
        }
      } else {
        virtualAncestor = false;
        recordCollectionAction(context, "existing", walked, collection);
      }

      context._collectionCache.set(path, collection);
      parent = collection;
    }
    return parent;
  }

  function normalizeItemList(items) {
    if (!items) return [];
    return Array.isArray(items) ? items.filter(Boolean) : [items];
  }

  async function searchItems(context, field, value) {
    const search = new context.Zotero.Search();
    search.libraryID = context.libraryID;
    search.addCondition(field, "is", value);
    search.addCondition("includeDeleted", "true");
    const ids = await search.search();
    if (!ids || ids.length === 0) return [];
    return normalizeItemList(await context.Zotero.Items.getAsync(ids));
  }

  function isAttachment(item) {
    return Boolean(item && typeof item.isAttachment === "function" && item.isAttachment());
  }

  function isNote(item) {
    return Boolean(item && typeof item.isNote === "function" && item.isNote());
  }

  function itemHasTag(item, tag) {
    return Boolean(item && typeof item.hasTag === "function" && item.hasTag(tag));
  }

  function itemIdentity(item) {
    if (!item) return "<missing>";
    return item.key || `itemID:${item.id}`;
  }

  async function validateStoredAttachment(context, item, label) {
    if (!item) throw new Error(`${label} was not found`);
    if (item.deleted) throw new Error(`${label} resolves to a deleted item`);
    if (!isAttachment(item)) throw new Error(`${label} is not an attachment`);
    if (item.parentKey || item.parentItemID) {
      throw new Error(`${label} is not standalone`);
    }
    const expectedMode = context.Zotero.Attachments.LINK_MODE_IMPORTED_FILE;
    if (item.attachmentLinkMode !== expectedMode) {
      throw new Error(`${label} is not a stored attachment`);
    }
    if (typeof item.getFilePathAsync !== "function") {
      throw new Error(`${label} does not have a readable stored file`);
    }
    const filePath = await item.getFilePathAsync();
    if (typeof filePath !== "string" || !filePath) {
      throw new Error(`${label} does not have a readable stored file`);
    }
    if (context.fileExists && !(await context.fileExists(filePath))) {
      throw new Error(`${label} does not have a readable stored file`);
    }
    return filePath;
  }

  function hashTags(item) {
    if (!item || typeof item.getTags !== "function") return [];
    return item.getTags()
      .map((entry) => (typeof entry === "string" ? entry : entry && entry.tag))
      .filter((tag) => typeof tag === "string" && tag.startsWith("games-sha256:"));
  }

  function rejectConflictingHashTags(item, expectedTag) {
    const conflicts = hashTags(item).filter((tag) => tag !== expectedTag);
    if (conflicts.length) {
      throw new Error(
        `${itemIdentity(item)} has conflicting GAMES hash tag(s): ${conflicts.join(", ")}`,
      );
    }
  }

  async function findShaTaggedAttachments(context, marker) {
    const items = await searchItems(context, "tag", marker);
    return items.filter(
      (item) =>
        item.libraryID === context.libraryID
        && itemHasTag(item, marker),
    );
  }

  async function findTemporaryAttachments(context, title) {
    const items = await searchItems(context, "title", title);
    return items.filter(
      (item) =>
        item.libraryID === context.libraryID
        && isAttachment(item)
        && typeof item.getField === "function"
        && item.getField("title") === title,
    );
  }

  function sameItem(left, right) {
    if (!left || !right) return false;
    if (left.id && right.id) return left.id === right.id;
    return Boolean(left.key && right.key && left.key === right.key);
  }

  function relativePathParts(relativePath) {
    const value = assertNonEmptyString(relativePath, "record.relative_path")
      .replace(/\\/g, "/");
    if (value.startsWith("/") || /^[A-Za-z]:\//.test(value)) {
      throw new Error("record.relative_path must be workspace-relative");
    }
    const parts = value.split("/");
    if (parts.some((part) => !part || part === "." || part === "..")) {
      throw new Error("record.relative_path contains an unsafe path component");
    }
    return parts;
  }

  function resolveSourcePath(context, relativePath) {
    const parts = relativePathParts(relativePath);
    const workspaceRoot = assertNonEmptyString(
      context.workspaceRoot,
      "context.workspaceRoot",
    );
    if (typeof context.resolveSourcePath === "function") {
      return context.resolveSourcePath(workspaceRoot, parts, relativePath);
    }
    const runtime = nodeRuntime();
    if (runtime) {
      const absoluteRoot = runtime.path.resolve(workspaceRoot);
      const resolved = runtime.path.resolve(absoluteRoot, ...parts);
      if (
        resolved !== absoluteRoot
        && !resolved.startsWith(`${absoluteRoot}${runtime.path.sep}`)
      ) {
        throw new Error("record.relative_path escapes context.workspaceRoot");
      }
      return resolved;
    }
    const PathUtils = context.PathUtils || (root && root.PathUtils);
    if (!PathUtils || typeof PathUtils.join !== "function") {
      throw new Error("PathUtils.join is unavailable; provide resolveSourcePath");
    }
    return PathUtils.join(workspaceRoot, ...parts);
  }

  async function verifyRecoveredItem(context, item, record, label) {
    await validateStoredAttachment(context, item, label);
    if (typeof context.verifyStoredFileHash !== "function") {
      throw new Error("verifyStoredFileHash is required to resume an inflight import");
    }
    const verification = await context.verifyStoredFileHash(item, record.sha256);
    const matches = verification === true
      || (typeof verification === "string"
        && verification.toLowerCase() === record.sha256);
    if (!matches) {
      throw new Error(`${label} stored-file SHA-256 mismatch`);
    }
  }

  async function updateInflight(context, sha256, state) {
    if (!context.inflight) context.inflight = {};
    if (state === null) {
      delete context.inflight[sha256];
    } else {
      context.inflight[sha256] = { ...state };
    }
    if (typeof context.journalInflight === "function") {
      await context.journalInflight(sha256, state);
    }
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

  function validateRecord(record) {
    if (!record || typeof record !== "object" || Array.isArray(record)) {
      throw new Error("catalog document must be an object");
    }
    record.sha256 = normalizeSha256(record.sha256, "record.sha256");
    assertNonEmptyString(record.relative_path, "record.relative_path");
    assertNonEmptyString(record.course, "record.course");
    assertNonEmptyString(record.content_kind, "record.content_kind");
    assertNonEmptyString(record.title, "record.title");
    assertNonEmptyString(record.mime_type, "record.mime_type");
    if (
      record.existing_zotero_key !== null
      && record.existing_zotero_key !== undefined
      && (typeof record.existing_zotero_key !== "string"
        || !record.existing_zotero_key)
    ) {
      throw new Error("record.existing_zotero_key must be null or a non-empty string");
    }
    return record;
  }

  async function importRecord(context, inputRecord) {
    const record = validateRecord({ ...inputRecord });
    const courseCollection = context.courseCollections
      && context.courseCollections[record.course];
    if (!courseCollection) {
      throw new Error(`Missing course collection ${record.course}`);
    }
    const marker = `games-sha256:${record.sha256}`;

    let keyItem = null;
    if (record.existing_zotero_key) {
      keyItem = await context.Zotero.Items.getByLibraryAndKeyAsync(
        context.libraryID,
        record.existing_zotero_key,
      );
      if (!keyItem) {
        throw new Error(
          `Catalog Zotero key ${record.existing_zotero_key} was not found`,
        );
      }
      if (keyItem.deleted) {
        throw new Error(`Catalog key resolves to deleted Zotero item ${keyItem.key}`);
      }
      await validateStoredAttachment(
        context,
        keyItem,
        `Catalog Zotero key ${record.existing_zotero_key}`,
      );
      rejectConflictingHashTags(keyItem, marker);
    }

    const tagged = await findShaTaggedAttachments(context, marker);
    if (tagged.length > 1) {
      throw new Error(`Ambiguous games-sha256 identity ${marker}: ${tagged.length} items`);
    }
    const taggedItem = tagged[0] || null;
    if (taggedItem) {
      if (taggedItem.deleted) {
        throw new Error(`Found deleted item for games-sha256 identity ${marker}`);
      }
      await validateStoredAttachment(context, taggedItem, marker);
      rejectConflictingHashTags(taggedItem, marker);
    }
    if (keyItem && taggedItem && !sameItem(keyItem, taggedItem)) {
      throw new Error(
        `Catalog key ${keyItem.key} conflicts with games-sha256 identity ${marker}`,
      );
    }

    let existing = keyItem || taggedItem;
    const inflight = context.inflight && context.inflight[record.sha256];
    let resumedCreation = false;
    if (existing) {
      if (inflight && inflight.itemKey && inflight.itemKey !== existing.key) {
        throw new Error(
          `Inflight item ${inflight.itemKey} conflicts with ${itemIdentity(existing)}`,
        );
      }
      resumedCreation = Boolean(inflight && !record.existing_zotero_key);
      if (!context.dryRun) {
        applyMetadata(existing, record, courseCollection.id);
        await existing.saveTx({ skipSelect: true });
        if (inflight) await updateInflight(context, record.sha256, null);
      }
      return {
        action: resumedCreation ? "created" : "reused",
        itemKey: existing.key,
        sha256: record.sha256,
        course: record.course,
        relative_path: record.relative_path,
        resumed: resumedCreation,
      };
    }

    if (inflight) {
      if (inflight.itemKey) {
        existing = await context.Zotero.Items.getByLibraryAndKeyAsync(
          context.libraryID,
          inflight.itemKey,
        );
        if (!existing) {
          throw new Error(`Inflight Zotero item ${inflight.itemKey} was not found`);
        }
        await verifyRecoveredItem(
          context,
          existing,
          record,
          `Inflight Zotero item ${inflight.itemKey}`,
        );
        rejectConflictingHashTags(existing, marker);
      } else {
        const temporaryTitle = inflight.temporaryTitle
          || temporaryTitleForSha(record.sha256);
        const candidates = await findTemporaryAttachments(context, temporaryTitle);
        if (candidates.length > 1) {
          throw new Error(
            `Ambiguous temporary import title for ${record.sha256}: ${candidates.length} items`,
          );
        }
        if (candidates.length === 1) {
          existing = candidates[0];
          await verifyRecoveredItem(
            context,
            existing,
            record,
            `Temporary import ${record.sha256}`,
          );
          rejectConflictingHashTags(existing, marker);
          await updateInflight(context, record.sha256, {
            phase: "imported",
            temporaryTitle,
            itemKey: existing.key,
          });
        }
      }
      if (existing) {
        if (!context.dryRun) {
          applyMetadata(existing, record, courseCollection.id);
          await existing.saveTx({ skipSelect: true });
          await updateInflight(context, record.sha256, null);
        }
        return {
          action: "created",
          itemKey: existing.key,
          sha256: record.sha256,
          course: record.course,
          relative_path: record.relative_path,
          resumed: true,
        };
      }
    }

    const file = resolveSourcePath(context, record.relative_path);
    if (context.fileExists && !(await context.fileExists(file))) {
      throw new Error(`Raw source file does not exist: ${record.relative_path}`);
    }
    if (context.dryRun) {
      return {
        action: "planned",
        itemKey: null,
        sha256: record.sha256,
        course: record.course,
        relative_path: record.relative_path,
      };
    }

    const temporaryTitle = temporaryTitleForSha(record.sha256);
    await updateInflight(context, record.sha256, {
      phase: "before-import",
      temporaryTitle,
    });

    const imported = await context.Zotero.Attachments.importFromFile({
      file,
      libraryID: context.libraryID,
      title: temporaryTitle,
      contentType: record.mime_type,
      collections: [courseCollection.id],
      saveOptions: { skipSelect: true },
    });
    if (!imported || !imported.key) {
      throw new Error(`importFromFile returned no item key for ${record.sha256}`);
    }
    await updateInflight(context, record.sha256, {
      phase: "imported",
      temporaryTitle,
      itemKey: imported.key,
    });

    applyMetadata(imported, record, courseCollection.id);
    await imported.saveTx({ skipSelect: true });
    await updateInflight(context, record.sha256, null);
    return {
      action: "created",
      itemKey: imported.key,
      sha256: record.sha256,
      course: record.course,
      relative_path: record.relative_path,
      resumed: false,
    };
  }

  function indexNoteHTML() {
    const rows = COURSE_COLLECTIONS
      .map((course) => `<li>${course}</li>`)
      .join("");
    return [
      "<h1>GAMES Series Curriculum</h1>",
      "<p>Offline lecture notes, assignments, papers, and course documentation.</p>",
      `<ul>${rows}</ul>`,
    ].join("");
  }

  async function ensureIndexNote(context, indexCollection) {
    const matches = (await searchItems(context, "tag", INDEX_NOTE_TAG)).filter(
      (item) =>
        item.libraryID === context.libraryID
        && itemHasTag(item, INDEX_NOTE_TAG),
    );
    if (matches.length > 1) {
      throw new Error(`Ambiguous study-index note: found ${matches.length}`);
    }
    if (matches.length === 1 && matches[0].deleted) {
      throw new Error("Found deleted study-index note");
    }
    if (matches.length === 1 && !isNote(matches[0])) {
      throw new Error("Study-index marker belongs to an item that is not a note");
    }

    const existing = matches[0] || null;
    if (context.dryRun) {
      return {
        action: existing ? "reused" : "planned",
        itemKey: existing ? existing.key : null,
      };
    }

    const note = existing || new context.Zotero.Item("note");
    if (existing) {
      note.addToCollection(indexCollection.id);
    } else {
      note.libraryID = context.libraryID;
      note.setCollections([indexCollection.id]);
    }
    note.setNote(indexNoteHTML());
    note.addTag("GAMES Series", 0);
    note.addTag(INDEX_NOTE_TAG, 0);
    await note.saveTx({ skipSelect: true });
    return {
      action: existing ? "reused" : "created",
      itemKey: note.key,
    };
  }

  function requireRootCollection(context) {
    const matches = context.Zotero.Collections
      .getByLibrary(context.libraryID, false, true)
      .filter((collection) => collection.name === ROOT_COLLECTION);
    if (matches.some((collection) => collection.deleted)) {
      throw new Error(`Found deleted ${ROOT_COLLECTION} collection identity`);
    }
    if (matches.length !== 1) {
      throw new Error(
        `Expected unique ${ROOT_COLLECTION} collection; found ${matches.length}`,
      );
    }
    return matches[0];
  }

  function parentDirectory(filePath) {
    const normalized = filePath.replace(/[\\/]+$/, "");
    const index = Math.max(normalized.lastIndexOf("/"), normalized.lastIndexOf("\\"));
    return index > 0 ? normalized.slice(0, index) : ".";
  }

  function isAbsolutePath(filePath, environment) {
    const runtime = nodeRuntime();
    if (runtime) return runtime.path.isAbsolute(filePath);
    const PathUtils = environment.PathUtils || (root && root.PathUtils);
    if (PathUtils && typeof PathUtils.isAbsolute === "function") {
      return PathUtils.isAbsolute(filePath);
    }
    return filePath.startsWith("/")
      || /^[A-Za-z]:[\\/]/.test(filePath)
      || filePath.startsWith("\\\\");
  }

  async function validateDefaultProgressTarget(filePath, environment) {
    if (
      typeof filePath !== "string"
      || !filePath.trim()
      || !isAbsolutePath(filePath, environment)
    ) {
      throw new Error("progressPath must be a non-empty absolute path");
    }
    const directory = parentDirectory(filePath);
    const exists = environment.fileExists || defaultFileExists(environment);
    if (!(await exists(directory))) {
      throw new Error(`Progress parent directory does not exist: ${directory}`);
    }
  }

  async function sha256File(filePath, environment) {
    const runtime = nodeRuntime();
    if (runtime) {
      return new Promise((resolve, reject) => {
        const hash = runtime.crypto.createHash("sha256");
        const stream = runtime.fs.createReadStream(filePath);
        stream.on("error", reject);
        stream.on("data", (chunk) => hash.update(chunk));
        stream.on("end", () => resolve(hash.digest("hex")));
      });
    }
    const IOUtils = environment.IOUtils || (root && root.IOUtils);
    const cryptoAPI = root && root.crypto;
    if (
      IOUtils
      && typeof IOUtils.read === "function"
      && cryptoAPI
      && cryptoAPI.subtle
    ) {
      const bytes = await IOUtils.read(filePath);
      const digest = await cryptoAPI.subtle.digest("SHA-256", bytes);
      return Array.from(new Uint8Array(digest))
        .map((byte) => byte.toString(16).padStart(2, "0"))
        .join("");
    }
    throw new Error("No SHA-256 file implementation is available");
  }

  function defaultFileExists(environment) {
    const runtime = nodeRuntime();
    if (runtime) {
      return async (filePath) => {
        try {
          await runtime.fs.promises.access(filePath, runtime.fs.constants.R_OK);
          return true;
        } catch (_error) {
          return false;
        }
      };
    }
    const IOUtils = environment.IOUtils || (root && root.IOUtils);
    if (!IOUtils || typeof IOUtils.exists !== "function") {
      throw new Error("IOUtils.exists is unavailable; provide fileExists");
    }
    return (filePath) => IOUtils.exists(filePath);
  }

  async function defaultReadJSON(filePath, environment) {
    const runtime = nodeRuntime();
    if (runtime) {
      return JSON.parse(await runtime.fs.promises.readFile(filePath, "utf8"));
    }
    const Zotero = environment.Zotero;
    return JSON.parse(await Zotero.File.getContentsAsync(filePath));
  }

  async function defaultReadProgress(filePath, environment) {
    if (!filePath) return null;
    const exists = environment.fileExists || defaultFileExists(environment);
    if (!(await exists(filePath))) return null;
    return defaultReadJSON(filePath, environment);
  }

  async function defaultWriteProgress(filePath, report, environment) {
    assertNonEmptyString(filePath, "progressPath");
    const directory = parentDirectory(filePath);
    const exists = environment.fileExists || defaultFileExists(environment);
    if (!(await exists(directory))) {
      throw new Error(`Progress parent directory does not exist: ${directory}`);
    }
    const contents = `${JSON.stringify(report, null, 2)}\n`;
    const runtime = nodeRuntime();
    if (runtime) {
      const temporary = `${filePath}.tmp-${runtime.process ? runtime.process.pid : Date.now()}`;
      await runtime.fs.promises.writeFile(temporary, contents, "utf8");
      await runtime.fs.promises.rename(temporary, filePath);
      return;
    }
    await environment.Zotero.File.putContentsAsync(filePath, contents);
  }

  function snapshotSyncPreferences(Zotero) {
    return SYNC_PREFS.map((name) => ({
      name,
      value: Zotero.Prefs.get(name),
      hadUserValue: Zotero.Prefs.prefHasUserValue(name),
    }));
  }

  function restoreOnePreference(Zotero, snapshot) {
    if (snapshot.hadUserValue) {
      Zotero.Prefs.set(snapshot.name, snapshot.value);
    } else {
      Zotero.Prefs.clear(snapshot.name);
    }
  }

  function restoreSyncPreferences(Zotero, snapshots) {
    if (!snapshots) return [];
    const errors = [];
    const autoSync = snapshots.find((snapshot) => snapshot.name === "sync.autoSync");
    if (autoSync) {
      try {
        restoreOnePreference(Zotero, autoSync);
      } catch (error) {
        errors.push(error);
      }
    }
    for (const snapshot of snapshots) {
      if (snapshot.name === "sync.autoSync") continue;
      try {
        restoreOnePreference(Zotero, snapshot);
      } catch (error) {
        errors.push(error);
      }
    }
    return errors;
  }

  function restorationAggregate(errors) {
    const message = `Failed to restore sync preferences (${errors.length} error(s))`;
    const aggregate = typeof AggregateError === "function"
      ? new AggregateError(errors, message)
      : new Error(message);
    aggregate.restorationErrors = errors;
    return aggregate;
  }

  function attachRestorationErrors(primaryError, errors) {
    const error = primaryError instanceof Error
      ? primaryError
      : new Error(String(primaryError));
    error.restorationErrors = errors;
    error.restorationError = restorationAggregate(errors);
    return error;
  }

  function validateCatalog(catalog) {
    if (!catalog || typeof catalog !== "object" || !Array.isArray(catalog.documents)) {
      throw new Error("Catalog must contain a documents array");
    }
    const seen = new Set();
    const seenExistingKeys = new Map();
    const documents = catalog.documents.map((input) => validateRecord({ ...input }));
    for (const record of documents) {
      if (seen.has(record.sha256)) {
        throw new Error(`Catalog contains duplicate SHA-256 ${record.sha256}`);
      }
      seen.add(record.sha256);
      if (record.existing_zotero_key) {
        const previousSha = seenExistingKeys.get(record.existing_zotero_key);
        if (previousSha) {
          throw new Error(
            "Catalog contains duplicate existing_zotero_key "
            + `${record.existing_zotero_key} for ${previousSha} and ${record.sha256}`,
          );
        }
        seenExistingKeys.set(record.existing_zotero_key, record.sha256);
      }
      if (!COURSE_COLLECTIONS.includes(record.course)) {
        throw new Error(`Catalog contains unsupported course ${record.course}`);
      }
    }
    return documents;
  }

  function reportEntry(result) {
    return {
      sha256: result.sha256,
      course: result.course,
      relative_path: result.relative_path,
      itemKey: result.itemKey || null,
      resumed: Boolean(result.resumed),
    };
  }

  async function runUnlocked(options = {}) {
    const Zotero = options.Zotero || (root && root.Zotero);
    if (!Zotero) throw new Error("Zotero API is unavailable");
    const libraryID = options.libraryID === undefined
      ? Zotero.Libraries.userLibraryID
      : options.libraryID;
    if (!Number.isInteger(libraryID)) throw new Error("libraryID must be an integer");
    const dryRun = options.dryRun !== false;
    const environment = {
      Zotero,
      IOUtils: options.IOUtils || (root && root.IOUtils),
      PathUtils: options.PathUtils || (root && root.PathUtils),
    };
    environment.fileExists = options.fileExists || defaultFileExists(environment);

    const readJSON = options.readJSON
      || ((filePath) => defaultReadJSON(filePath, environment));
    const catalog = options.catalog
      || await readJSON(assertNonEmptyString(options.catalogPath, "catalogPath"));
    const documents = validateCatalog(catalog);
    let selectedDocuments = documents;
    let onlySha256 = null;
    if (options.onlySha256 !== undefined && options.onlySha256 !== null) {
      onlySha256 = normalizeSha256(options.onlySha256, "onlySha256");
      selectedDocuments = documents.filter((record) => record.sha256 === onlySha256);
      if (selectedDocuments.length !== 1) {
        throw new Error(`Canary SHA-256 was not found exactly once: ${onlySha256}`);
      }
    }

    if (!options.progressWriter) {
      await validateDefaultProgressTarget(options.progressPath, environment);
    }

    const progressReader = options.progressReader
      || (() => defaultReadProgress(options.progressPath, environment));
    const previousProgress = await progressReader();
    const report = {
      schema_version: 1,
      dry_run: dryRun,
      only_sha256: onlySha256,
      total_catalog_records: documents.length,
      selected: selectedDocuments.length,
      processed: 0,
      created: [],
      reused: [],
      planned: [],
      failed: [],
      inflight: clonePlainObject(previousProgress && previousProgress.inflight),
      collections: { created: [], reused: [], planned: [], existing: [] },
      note: { action: "pending", itemKey: null },
      started_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      complete: false,
    };
    // `reused` is the public spelling for items; collection paths use `existing`.
    delete report.collections.reused;

    const progressWriter = options.progressWriter
      || ((value) => defaultWriteProgress(options.progressPath, value, environment));
    async function persist() {
      report.updated_at = new Date().toISOString();
      await progressWriter(report);
    }

    const context = {
      Zotero,
      libraryID,
      dryRun,
      workspaceRoot: options.workspaceRoot,
      PathUtils: environment.PathUtils,
      fileExists: environment.fileExists,
      resolveSourcePath: options.resolveSourcePath,
      courseCollections: {},
      collectionActions: report.collections,
      inflight: report.inflight,
      verifyStoredFileHash: options.verifyStoredFileHash
        || (async (item) => {
          const filePath = await item.getFilePathAsync();
          return sha256File(filePath, environment);
        }),
      journalInflight: async (sha256, state) => {
        if (state === null) delete report.inflight[sha256];
        else report.inflight[sha256] = { ...state };
        await persist();
      },
    };

    let syncSnapshot = null;
    let syncToggleAttempted = false;
    let primaryError = null;
    let restorationErrors = [];
    let outcome = null;
    try {
      // This is both the initial restart journal and the last writability check.
      // It must succeed before any Zotero item, collection, note, or preference
      // mutation occurs.
      await persist();
      if (!dryRun) {
        syncSnapshot = snapshotSyncPreferences(Zotero);
        const autoSync = syncSnapshot.find(
          (snapshot) => snapshot.name === "sync.autoSync",
        );
        if (autoSync && autoSync.value === true) {
          syncToggleAttempted = true;
          Zotero.Prefs.set("sync.autoSync", false);
        }
      }

      requireRootCollection(context);
      const basePath = [ROOT_COLLECTION, CURRICULUM_COLLECTION];
      await ensureCollectionPath(context, basePath);
      const indexCollection = await ensureCollectionPath(
        context,
        [...basePath, INDEX_COLLECTION],
      );
      for (const course of COURSE_COLLECTIONS) {
        context.courseCollections[course] = await ensureCollectionPath(
          context,
          [...basePath, course],
        );
      }
      report.note = await ensureIndexNote(context, indexCollection);

      for (const record of selectedDocuments) {
        try {
          const result = await importRecord(context, record);
          report[result.action].push(reportEntry(result));
        } catch (error) {
          report.failed.push({
            sha256: record.sha256,
            course: record.course,
            relative_path: record.relative_path,
            error: errorText(error),
          });
        }
        report.processed += 1;
        await persist();
      }
      report.complete = true;
      await persist();
      outcome = report;
    } catch (error) {
      primaryError = error;
    } finally {
      if (syncToggleAttempted) {
        restorationErrors = restoreSyncPreferences(Zotero, syncSnapshot);
      }
    }

    if (primaryError) {
      if (restorationErrors.length) {
        throw attachRestorationErrors(primaryError, restorationErrors);
      }
      throw primaryError;
    }
    if (restorationErrors.length) {
      throw restorationAggregate(restorationErrors);
    }
    return outcome;
  }

  async function run(options = {}) {
    const lockOwner = root || run;
    if (lockOwner[RUN_LOCK_KEY]) {
      throw new Error("A GAMES Zotero importer run is already running");
    }
    lockOwner[RUN_LOCK_KEY] = true;
    try {
      return await runUnlocked(options);
    } finally {
      delete lockOwner[RUN_LOCK_KEY];
    }
  }

  return Object.freeze({
    COURSE_COLLECTIONS,
    INDEX_NOTE_TAG,
    ROOT_COLLECTION,
    SYNC_PREFS,
    applyMetadata,
    ensureCollectionPath,
    importRecord,
    run,
    temporaryTitleForSha,
  });
});
