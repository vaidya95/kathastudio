# Katha AI Studio

Windows desktop workspace for preparing illustrated stories. Phase 4 has begun with offline art direction, character descriptions and reusable scene prompts. Image generation, voices and video export are not yet available.

## Launch

Double-click **Launch Katha.cmd** in this prepared checkout or run the following in Git Bash from the repository root.

```bash
./.venv/Scripts/python.exe -m katha
```

Select .venv/Scripts/python.exe in VS Code. This checkout uses a local Python 3.12.16 runtime in .python and a uv virtual environment. Keep both directories in place.

## Fresh checkout

Installation requires internet for packages. With Python 3.12 on PATH, verify the version first. Python 3.11 is also targeted but untested.

```bash
python --version
git --version
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
```

If only Python 3.13 is available, use this alternative from a fresh checkout.

```bash
python -m pip install --target .bootstrap uv
export UV_PYTHON_INSTALL_DIR="$(pwd -W)/.python"
export UV_CACHE_DIR="$(pwd -W)/.uv-cache"
./.bootstrap/bin/uv.exe venv --python 3.12 --managed-python .venv
./.bootstrap/bin/uv.exe pip install -r requirements.txt
```

After either installation, run `./.venv/Scripts/python.exe setup_ocr.py` in Git Bash. This verifies local files and downloads missing or mismatched files (about 7 MB total) from [Tesseract tessdata_fast 4.1.0](https://github.com/tesseract-ocr/tessdata_fast/tree/4.1.0) over HTTPS. Keep tessdata beside katha. The prepared checkout already has these files.

PySide6 6.9.3 provides Qt, Pillow 12.2.0 decodes photos and pytest 8.4.2 runs tests. SQLite ships with Python. The Windows x64 tesserocr 2.13.0 wheel provides Tesseract 5.5.4. OpenCV headless 5.1.0.95 and NumPy 2.5.5 preprocess pages. No keys, GPU or external server required.

## Workflow

1. Select **New project** and enter a name. Choose Marathi, Hindi or English.
2. Use **Add photos** or drag local JPG, JPEG and PNG files into the open project. Select a page to preview, move or remove it. A failed import adds none of that batch.
3. In **Story Editor**, type or paste Unicode text, or select **Extract all pages**. Auto reads all three languages and suggests one using script and common words. For short, mixed or ambiguous text, select the language in the header and choose **Project language** in the OCR menu. For best results use sharp, upright, evenly lit photos. Use material you own or have permission to use.
4. Press **Ctrl+S** to save all changes. Double-click a project on Dashboard or My Projects to resume. Duplicate creates an independent editable copy.
5. Use **Characters** and **Scenes** to set an illustration style, maintain reusable character appearance descriptions and compose scene prompts from the storyboard. Save with Ctrl+S. Voice and Video Studio are planned.

Review and correct the OCR draft before applying it. **Append to story** keeps existing text. **Replace story** supports Undo. **Cancel** leaves your story untouched. Recognition cancellation takes effect between pages. Save photos before OCR to enable automatic reuse of completed pages on retry. Save again after accepting edits.

The default workspace is ~/Katha AI Studio under your Windows user profile. Close the app before backing up the entire directory. The SQLite file contains original photos, OCR cache and text in unencrypted form. Set the process variable KATHA_HOME before launch to select another writable folder. This opens a separate library. The app does not read .env automatically.

## YouTube Planner

Open a project and select **YouTube Planner**. Choose a format, target seconds and speaking pace. Start with vertical at 60 seconds for a Short or wide for a regular video. The estimate counts whitespace-separated words in Story Editor and assumes uninterrupted narration. Allow extra time for pauses, titles and transitions. Check the actual rendered duration before uploading.

Draft a title and description, add credits and choose the intended audience. Ctrl+S saves the plan locally. Copy each field individually into YouTube Studio. **Export upload notes** writes a UTF-8 text file with the metadata and private reminders. Keep those reminders out of the public description. This feature does not render or upload video, access a channel or check rights.

The planner uses [YouTube Shorts guidance](https://support.google.com/youtube/answer/15424877?hl=en) and [upload details](https://support.google.com/youtube/answer/57404?hl=en). Confirm settings in Studio before publishing.

## Story Director

1. Open a project. Check the source text and project language in Story Editor. Save a copy before experimenting with an existing storyboard.
2. Set format, duration and reading speed in YouTube Planner. Story Director uses those settings to calculate a spoken word budget.
3. Open **Story Director**, select a provider and click **Create plan**. Local AI uses the CPU and may take several minutes. English uses generative drafting. Marathi and Hindi select sentences, titles, summary excerpts and quoted dialogue directly from the source, use simple name and place matching, and use AI to choose framing, lighting and mood. This keeps the small model from freely rewriting Devanagari dialogue. Check missing details and blank fields. A repeated request with identical story, settings and provider reuses the original result. Replacing a plan resets manual storyboard edits.
4. Review title, summary, characters and locations. Use the Overview dropdown to select a scene. Edit narration, dialogue and visual prompts. Add a scene after the selection, move it earlier or later, or remove it. Timings estimate spoken words including speaker labels and exclude pauses.
5. Use **Compare source** to check and correct spoken lines alongside the original. Save changes in the dialog to apply them to the draft. Use Ctrl+S for drafts or **Approve and save** after reviewing. Changes to the plan, source text, language, duration, pace or format invalidate approval. **Use title on YouTube** copies the reviewed title to the local planner after confirmation.

### Local choices

The prepared workspace includes the [Qwen3 1.7B Q4_K_M model](https://huggingface.co/unsloth/Qwen3-1.7B-GGUF) and llama-cpp-python 0.3.19. CPU only. For another checkout, install the optional runtime and download the 1.11 GB model only with approval. These two setup commands require internet.

```bash
./.bootstrap/bin/uv.exe pip install --only-binary :all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu -r requirements-ai.txt
./.venv/Scripts/python.exe setup_model.py
```

If using a pip-based environment without uv, replace `./.bootstrap/bin/uv.exe pip` with `./.venv/Scripts/python.exe -m pip`. The installer checks the file against its pinned SHA-256. Local inference has room for about 3,072 input tokens including instructions. Split long stories into separate projects. Small models may invent details, mix languages or lose the ending. Review every scene against the source before use.

**Offline sentence extraction** is a separate, non-generative fallback. It selects sentences by word frequency and budget, recognizes a limited vocabulary of people and places, and separates double-quoted speech. It can omit important details. You can also write a manual plan directly.

### Optional cloud AI

Only choose this option if you intend to send your story and targets to a trusted provider. It needs internet, an HTTPS host supporting JSON mode on POST /v1/chat/completions and an API key. Set the process variables in .env.example before launch. Use a hostname without a scheme or path, a model name and current input and output prices in USD per million tokens. Enter the key in the masked dialog for each authorized call. No key is saved by the app.

The estimate uses UTF-8 input bytes plus overhead and a maximum of 3,072 output tokens at the rates you supply. It is approximate and excludes extra provider fees. Confirm the displayed destination and estimate before proceeding. If interrupted, check provider billing before approving a retry. Results and edited drafts are stored in the unencrypted local database. Cloud integration has no automatic retries.

## Character and scene art

The Phase 4 workspace currently saves illustration styles, character appearance descriptions and scene prompt overrides with each project. **Add storyboard characters** copies names from Story Director. **Compose consistent prompt** combines the chosen style, character descriptions and the selected scene direction; **Copy prompt** places it on the clipboard. Scene prompt overrides follow their storyboard scene when scenes are reordered.

This is art-direction groundwork only: it does not generate or import images. The selected next direction is a local image model, but no model has been chosen or downloaded and no image-model packages are installed. Image generation will remain unavailable until a specific model and download are approved. Local generation may require a large download, significant memory and slow CPU inference; it requires no paid call once installed.

## Verification

Run the optional local generation tests with `KATHA_TEST_MODEL=1 ./.venv/Scripts/python.exe -m pytest -q tests/test_director.py -k real_model`. They use original examples and verify structure, not language quality. No test contacts a cloud model.

```bash
./.venv/Scripts/python.exe -m pytest -q
KATHA_HOME="$(pwd -W)/workspace/smoke" ./.venv/Scripts/python.exe -m katha --smoke
```

The smoke window closes after 1.5 seconds. Check studio.log in the selected workspace for startup events.
