# Copilot Instructions for pyImg2ImgConvert

Tkinter GUI for batch image processing with strict separation between UI and image processing logic.

## Architecture

**Two-layer design:**
- [app.py](app.py) — Tkinter GUI that collects user options via `gather_options()` and submits batch jobs to background threads
- [processor.py](processor.py) — Pure image processing (no UI imports). Contains `ImagePipeline` class orchestrating transforms, `process_one()` worker for individual images, `run_batch()` for parallel execution
- [cli.py](cli.py) — Command-line interface wrapping `run_batch()` for headless use
- [profiles.json](profiles.json) — Preset user configurations

**Dependencies:** Pillow ≥12 (core), tkinterdnd2 (drag-drop), pillow-heif (HEIC/HEIF), ttkbootstrap (theming)

## Critical Data Flows

1. **UI → Processor**: `gather_options()` returns dict with transform keys (`format`, `resize`, `scale`, `strip_metadata`, `trim`, `watermark_*`, `quality`, `rename_mode`). Passed to `run_batch(files, output_dir, options, parallel=bool, progress_cb=callable)`.

2. **Batch execution**: `run_batch()` creates task tuples `(filepath, output_dir, options, index)`, executes via `ThreadPoolExecutor` if `parallel=True`, invokes `progress_cb(completed, total)` after each file. **Returns list of output paths only** — undo depends on this contract.

3. **Image processing pipeline**: `ImagePipeline(options).process_image(img)` chains:
   - `process_base()` → strip metadata, trim, resize/scale (cacheable operations)
   - `process_overlays()` → apply watermarks

4. **File naming**: `ImagePipeline.get_output_path()` applies rename modes: `"none"` adds index prefix, `"prefix"` adds user prefix, `"sequential"` is index only, `"pattern"` supports `{original}`, `{n}`, `{width}`, `{height}` placeholders. Index starts at 1, formatted as `{index:03}`.

5. **Preview caching**: `process_preview()` uses global `_PREVIEW_CACHE` keyed by `(filepath, mtime, base_options_hash)`. Pre-scales large images to 800×800 for speed; overlays applied fresh each call (not cached).

6. **Undo mechanism**: `ImageTool.undo_stack` collects returned output paths. `undo_last()` deletes files in reverse order.

## Implementation Patterns

**Watermarking (dual-mode):**
- `apply_watermark(img, source, opacity=128, **kwargs)` → returns new RGBA image
- **Text mode**: `watermark_type="text"`, `watermark_font_size` defaults to 5% of image height, uses `watermark_color` (hex string), font path from `watermark_font`, positions via `watermark_position` (bottom-right, top-left, center, etc.)
- **Image mode**: loads image file, scales by `watermark_scale` (default 0.25), positions with `watermark_padding` (default 20px)
- Both: opacity blended via alpha channel (0=transparent, 255=opaque)

**Format conversion:**
- `SUPPORTED_EXT` tuple defines allowed inputs (`.jpg`, `.png`, `.webp`, `.heic`, `.pdf`, etc.)
- `_pil_format_for(ext)` maps extension → PIL format string ("JPEG", "PNG", etc.)
- Output format from options `format` key
- JPEG output: RGBA→RGB with white background (JPEG has no alpha)
- PNG/WEBP: quality parameter applied if present

**Threading discipline:**
- GUI submits `task()` function to background daemon thread; long operations never touch Tkinter directly
- Progress updates via `progress_cb()` → calls `self.after(0, lambda: ...)` to queue UI updates safely
- Errors logged and shown via messagebox in main thread only

## Developer Workflows

**Install & run:**
```bash
pip install -r requirements.txt
python app.py          # GUI
python cli.py inputs -o output -f png --resize 800 600  # CLI
python -m unittest discover tests  # Tests
```

**Environment:** Virtual env available at `pyimg2imgconvert_venv/bin/python`

## When to Modify

**Add new transform option:**
1. Add Tkinter widget in [app.py](app.py) (e.g., checkbox, entry)
2. Extract value in `gather_options()` → add to options dict
3. Handle key in `ImagePipeline.process_base()` or `.process_overlays()`
4. If affects preview, update logic in [processor.py](processor.py) `process_preview()` and `_PREVIEW_CACHE` key generation if needed

**Add output format:**
1. Extend `SUPPORTED_EXT` in [processor.py](processor.py)
2. Add `ext → PIL_format` mapping in `_pil_format_for()`
3. Add format-specific `save_kwargs` (quality, optimize) in `ImagePipeline.save_image()`

**Modify file naming or return values:**
- `ImagePipeline.get_output_path()` returns path string; changing signature breaks undo
- `run_batch()` contract: **must return list of output path strings**
- Both are called from CLI too → changes affect headless usage

**Modify preview caching:**
- Cache key includes `(filepath, mtime, sorted_base_options)`
- Base options: those affecting image geometry (resize, scale, trim, strip_metadata)
- Overlay options not cached (applied fresh each preview call)
