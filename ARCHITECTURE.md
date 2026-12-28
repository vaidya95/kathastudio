# Architecture

The Python process owns one Qt event loop. katha/__main__.py wires config, Database, Library and Studio. config.py selects the workspace and rotates JSON logs. ui.py manages navigation, pending edits, dialogs and preview sizing. theme.py supplies Qt styles. QSettings persists the theme in studio.ini.

projects.py defines Project, Page and Library. tasks.py uses QThread for batch imports. Pillow validates formats, reduces previews to 960 pixels and applies EXIF orientation. Only the GUI thread updates widgets. During import, editing and closing are blocked. A failed batch leaves existing pages untouched.

database.py scopes SQLite connections and transactions. A save updates metadata, replaces ordered page links and prunes unreferenced images atomically. SHA-256 identifies shared image bytes. Opening reads thumbnails without loading original blobs. Copies share immutable images. History lists projects by last save, without revision tracking.

New projects are persisted immediately. Later edits stay in memory until saved. Switching or closing prompts for unsaved changes. SQLite writes run synchronously and large imports retain originals until save. Profile memory and save latency before large workloads. Use one app instance per workspace to avoid competing edits.

## Local OCR

Recognize runs katha/ocr.py on a QThread with its own Tesseract instance. Input comes from unsaved photos in memory or original SQLite blobs. Pillow corrects EXIF orientation. OpenCV normalizes grayscale contrast and enlarges small pages. Auto loads all three language packs and uses script counts and common words for an editable language suggestion. Page segmentation falls back to a single block for empty results.

Database initialization adds ocr_cache to existing libraries. Each saved page's nonempty raw result is committed separately by image hash and versioned language mode. Change the version when preprocessing or models change. Removing the last saved reference to a photo cascades to its cache. Only the review dialog's accepted draft enters the editor.

## YouTube planning

katha/youtube.py reads the current story for a rough word-based time estimate. Library persists the draft as Unicode JSON in youtube_plans with the project transaction. Projects without a plan start with their name and a vertical 60-second target. Notes export excludes the script. No network access is involved.

## Story planning

director.py defines the immutable Brief, scene timing, validation and sentence extraction. providers.py implements a common generate(brief) interface for local llama.cpp inference and optional HTTPS Chat Completions. Local inference uses a constrained JSON grammar. Every provider result passes through the same shape checks. These cannot check factual accuracy or translation quality.

director_ui.py reads planner targets and runs generation in PlanJob on a QThread. It displays one overview or scene at a time. The comparison dialog edits a temporary copy of spoken fields. Accepting corrections invalidates approval. A source fingerprint covers story text, language, target seconds, reading speed and format. The title and other publishing metadata are independent.

story_plans holds the editable draft in the same SQLite transaction as project data. director_jobs stores a separate reusable original by provider, version and brief hash, across projects in the workspace. Before cloud transmission a null result marks a pending request. A matching completed result avoids another call. A pending result triggers a billing warning because a failed response or interrupted process cannot prove that the provider did not charge. The API key is held only for the request. The application never retries automatically.

For English the local model drafts the plan. For Marathi and Hindi the extractive planner prepares the text and the model selects visual direction from constrained choices for each scene. This mode protects against translation drift observed during CPU tests. The cloud provider requests full generation for all three languages.

## Art direction

artwork_plans stores style guidance, character appearance descriptions and scene prompt overrides in the same transaction as project edits. ArtworkStudio keeps this data separate from the approved storyboard. Scene prompt overrides are keyed by a fingerprint of the storyboard's spoken lines and visual prompt so reordering scenes does not move a prompt to a different scene. Prompt composition repeats the style and character descriptions for each scene. No image backend or model is configured in this initial Phase 4 slice.

## Planned boundaries

Add approved local image generation and image asset persistence after selecting and approving a specific model. Introduce speech, subtitles, animation and rendering in their respective phases. Use approved plans for downstream generation. Keep credentials outside SQLite. Add schema migrations before modifying existing tables.
