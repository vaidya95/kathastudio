# Progress — 2026-12-26

## Phase 4 — Initial art direction slice (2026-12-28)

- Added project-persisted visual style guidance, reusable character appearance descriptions, storyboard-linked scene prompt overrides and prompt composition that repeats character/style guidance for consistency.
- Enabled Characters and Scenes navigation. Scene prompt overrides are keyed to storyboard content, so reordering scenes does not shift them to another scene.
- Validation: full suite passed 21 tests with 3 opt-in checks skipped; Windows smoke launch exited 0 and logged `studio_started`. The opt-in CPU model checks also passed 3/3 earlier today.
- Limitation: this slice does not generate or import artwork. The user selected a local image model direction; no specific image model, runtime packages or image downloads have been approved or installed. No network or paid image calls were made.
- Next: agree on the exact model and expected download/runtime footprint; then implement background CPU generation, image output persistence and regeneration before calling Phase 4 complete.

## Phase 3 — Story Director

- Added local Qwen3 1.7B CPU planning, offline extraction, optional HTTPS provider with consent and price estimate, plan cache, editing, comparison, timing, title transfer and approval. Drafts persist separately from reusable generation results.
- The approved 1,107,409,472-byte model was SHA-256 verified and excluded from Git. Use the tested 0.3.19 wheel in requirements-ai.txt. Version 0.3.38 failed CPU initialization here.
- Final standard suite passed 19 tests. Three additional opt-in real model tests passed separately in 56.66 seconds. Native Launch Katha.cmd --smoke exited 0. No paid calls or live cloud tests.
- Initial small-model drafts translated or invented Marathi and Hindi content. Local mode now selects source sentences and quoted speech, with model-selected camera framing, light and mood. Both samples preserved direct speech. English generative drafts can add details. Verify each scene. Free-form Marathi and Hindi generation remains unverified and is only requested via optional cloud mode.
- Next after approval, Phase 4 character and scene art using approved storyboards. No artwork or video generation implemented yet.

## YouTube Planner

Added local upload planning after Phase 2. All 12 tests passed and native Windows smoke launch exited 0. No upload integration or video generation. Future story planning should respect the selected word budget. Phase 6 should compare the rendered duration and dimensions with the plan. Await Phase 3 approval.

## Phase 2 complete

- Added offline tesserocr, OpenCV preprocessing, language suggestions, ordered background recognition, review and SQLite page caching. Three small tessdata_fast files verified locally. No paid services used.
- Ten tests passed on Windows, including real manual and Auto OCR on original Nirmala UI typeset samples, cached page reordering, cancel, append, replace and undo. Native Launch Katha.cmd --smoke exited 0.
- Remaining QA includes real phone photos, shadows, rotated layouts and mixed-language pages. Hindi and Marathi suggestions are heuristic. Cancellation waits for the current page. Save imported photos before recognition to persist the cache.
- Stop here for approval before Phase 3 story analysis and scene planning.

## Phase 1 history

- Empty Windows workspace initialized on Git main. Installed Git 2.47.0.windows.2 and Python 3.13.3 were detected. System installations unchanged.
- Local uv bootstrap, managed Python 3.12.16 and .venv created. Direct dependencies pinned in requirements.txt.
- Implemented desktop navigation, themes, project creation, history, duplication, photo selection and drop, background imports, preview, ordering, removal, language choice, manual text, save, reopen and unsaved-change prompts.
- Final Git Bash pytest run passed 5 tests. Coverage includes all three languages, invalid input, import, preview, reorder, removal, source-file independence, theme persistence and independent copies.
- Launch Katha.cmd --smoke ran with an isolated workspace. Final native window startup logged studio_started and exited with code 0.
- No known Phase 1 blocker. File picker, physical drag-and-drop and unsaved-change dialogs still need hands-on checks. Large imports may use substantial RAM. No standalone executable yet.
