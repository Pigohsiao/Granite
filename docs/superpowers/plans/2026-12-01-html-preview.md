# HTML Preview Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans and test-driven-development; implement each task with RED/GREEN evidence. User explicitly requests Terra implementation and Astra QA.

**Goal:** Add safe read-only .html/.htm preview alongside Markdown in the existing Windows application.

**Architecture:** Retain QTextBrowser and the existing Markdown renderer. Discover supported documents, dispatch HTML through a separate conservative HTML sanitizer, and extend reading history without feeding HTML into the Markdown index.

**Tech Stack:** Existing Python >=3.12, PySide6, Markdown, pytest; standard-library HTMLParser for structural sanitization, no new dependencies.

**Spec:** Requirements and acceptance rubric below constitute the design approved in the user's active goal following the proposed HTML feature plan.

provided_by_agent: GPT-6-Astra
provided_by_computer: local Windows workspace
processing_skill: superpowers:writing-plans
processed_at: 2026-12-01 Asia/Tokyo

## Global Constraints / Design

- Modify this project only; preserve existing STATUS_ALL.md changes. Never alter source Vault documents, ACLs, running processes, Git remotes, or commit/push without separate authorization.
- Case-insensitive .md/.html/.htm discovery; skip hidden/system directories and non-files. Do not expose resolved paths outside Vault (including symlinks).
- Render HTML documents and fragments as rich text: headings, paragraphs, bold/italic, lists, pre/code and real tables (including colspan/rowspan). Preserve Unicode and entities. Do not interpret HTML as Markdown or frontmatter.
- Use existing fonts/themes/zoom; UTF-8 and UTF-8 BOM supported. Read failure must show a clear message and preserve previous current document/history.
- Safe HTML subset, not a full browser: remove active elements/content (script, iframe, object, embed), event attributes, CSS imports/URLs and document redirects/base tags. Never automatically request network or arbitrary local resources. Images may show alt text; document this limit explicitly. Preserve safe basic formatting attributes; do not claim full CSS/JavaScript support.
- Only valid http/https anchors with hosts and no credentials survive and continue through the existing explicit-click external link routing; no javascript/data/file/UNC/custom schemes. Internal fragment anchors may work within the current document. Do not silently turn relative HTML links into Markdown wikilinks.
- HTML appears in file tree and recent/history, survives restart and back/forward, with saved scroll position. Markdown search/tags/backlinks remain Markdown-only for this iteration; clear stale Properties/backlinks when opening HTML and ignore late Markdown context callbacks.
- No new packages, no broad refactors, no changes to Markdown table normalization.

## Review Focus

1. Uppercase extensions, hidden folders, directory names ending in .html and symlink escapes: discovery tests.
2. Full document vs fragment, malformed nesting, entities and UTF-8 BOM: sanitizer and Qt tests.
3. Active markup and obfuscated URL schemes/resource loads: sanitizer and resource interception tests.
4. Switching MD -> HTML -> MD, recent/history/restart and delayed context events: UI tests.
5. Missing/unreadable/invalid UTF-8 file: error handling test, no partial state mutation.

## Task 1: Supported document discovery and reading history

Files: src/pigo_notes/services/vault_service.py, reading_session_service.py; corresponding tests/services/test_*.py. A tiny document_formats.py may centralize suffix predicates if useful.
Interfaces: VaultService.list_notes() -> list[Note] keeps its API; ReadingSessionService._valid(value: object) -> bool accepts all three suffixes; read_note(Path) -> str handles UTF-8 BOM explicitly.

- [x] Add failing tests for mixed nested .md/.HTML/.HtM files, exclusion of hidden folders and directories masquerading as files, resolved path containment, BOM reading, and HTML history record/reload/back/forward/pruning.
- [x] Run those service tests and record the expected missing-feature failures.
- [x] Implement discovery and history support; retain sorting, containment, MAX_RECENT=20 and existing state format.
- [x] Rerun service tests, confirm existing Markdown tests still pass. No commit requested.

## Task 2: Safe HTML rendering

Create src/pigo_notes/services/html_service.py and tests/services/test_html_service.py.
Interface: HtmlService.render(source: str) -> str, pure in-memory transformation with no file/network IO.

- [x] Write failing tests asserting semantic tags and four-column table preserved; Unicode/entities and document/fragment inputs work; scripts/active content/event attributes/resource URLs and dangerous anchors are absent. Cover mixed-case and entity-encoded scheme attacks, comments, malformed markup, and safe HTTP(S) anchors.
- [x] Run tests and capture RED before implementation.
- [x] Implement structural HTMLParser allowlist and explicit attribute/URL validation. Escape text/attribute serialization; do not use regex as the security boundary. Strip head metadata/CSS resource paths; surface image alt text instead of loading resources.
- [x] Run tests GREEN; include a real QTextDocument/QTextBrowser table assertion, not only HTML string comparisons.

## Task 3: UI integration without Markdown regressions

Modify src/pigo_notes/ui/main_window.py; add tests/ui/test_html_preview.py (reuse existing Qt fixtures).
Interfaces: _set_current_note retains its parameters and returns bool (success/failure), dispatching by suffix to HtmlService.render or MarkdownService.render. Successful read/render precedes current-note/history mutation. Callers must preserve failure messages; this reviewed contract migration replaces exception propagation to UI signals.

- [x] Write failing UI tests: tree selection of .html produces table/text, not literal tags; HTML with Markdown-looking text is not converted; current font controls still apply; file bytes unchanged.
- [x] Cover mixed-format history/restart/scroll, clear prior properties/backlinks and reject late MD context updates; never call request_note_context for HTML.
- [x] Cover read/decode failure without replacing prior preview/history; avoid unhandled exceptions from file-tree signals.
- [x] Implement minimal dispatch and error handling. Existing Markdown navigation/index behavior remains intact. Preserve tree expansion and selection behavior.
- [x] Run UI and service suites GREEN. Verify resources cannot load from HTML and unsafe links cannot invoke external handlers.

## Task 4: Documentation, full verification and independent Astra QA

- [x] Update README: extensions, supported rendering subset, no JS/CSS fidelity/automatic images, UTF-8 expectation, Markdown-only search/index. Append STATUS_ALL.md without replacing prior entries.
- [x] Run `$env:QT_QPA_PLATFORM='offscreen'; $env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` and `git diff --check`. Use fresh system temp basetemp if old project tmp directories deny access. Do not change ACLs or remove those folders.
- [x] Produce rendered Qt screenshot of a synthetic mixed-content HTML fixture for Astra visual inspection if supported; store diagnostics only in project .diagnostics. Do not open confidential source samples.
- [x] Terra reports changed paths, exact RED/GREEN commands/results, known limitations and deviations; Astra reviews actual diff and reruns tests independently. See 2026-12-01-html-final-qa.md.

## QA Rubric and Gate

Discovery/read-only behavior 20; rich HTML rendering 25; security/resource policy 25; UI/history/regression integration 20; documentation/test evidence 10 = 100.
Each score must cite test/code/runtime evidence. Any untested mandatory requirement is incomplete, not assumed passed. Any critical security bug, destructive source edit, crash or failed required test blocks acceptance regardless of arithmetic.
Acceptance strictly >95 points and all required gates passed. Below 90: return detailed findings to Terra. Scores 90–95 also require Terra corrections and repeat Astra QA. No fabricated visual evidence or automatic 100 for green tests.
