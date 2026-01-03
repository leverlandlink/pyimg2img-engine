# Contributing to pyImg2ImgConvert

Thank you for your interest in contributing! This document provides guidelines and instructions for contributing.

## Code of Conduct

Be respectful, inclusive, and professional in all interactions.

## How to Contribute

### Reporting Bugs

1. Check if the issue has already been reported
2. Provide a clear title and description
3. Include steps to reproduce
4. Specify your environment (OS, Python version, etc.)
5. Attach screenshots if applicable

### Suggesting Enhancements

1. Use a clear and descriptive title
2. Provide a step-by-step description
3. Explain the current behavior and expected behavior
4. Explain why this enhancement would be useful

### Pull Requests

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Make your changes
4. Run tests: `python -m unittest discover tests`
5. Commit with clear messages (`git commit -m 'Add AmazingFeature'`)
6. Push to your fork
7. Open a Pull Request with a clear description

## Development Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/pyImg2ImgConvert.git
   cd pyImg2ImgConvert
   ```

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Verify installation**:
   ```bash
   python app.py
   ```

## Testing

- Run tests before committing:
  ```bash
  python -m unittest discover tests
  ```
- Add tests for new features in the `tests/` directory
- Tests should not modify the repository state (use temporary directories)

## Code Style

- Follow PEP 8 conventions
- Use meaningful variable names
- Add docstrings to functions
- Keep functions focused and modular
- Comment complex logic

## Project Structure

The project uses a strict two-layer architecture separating UI from processing:

- `app.py` - Tkinter GUI application (`ImageTool` class)
  - Handles user interface and event binding
  - Collects options via `gather_options()`
  - Submits batch jobs to background threads
  - Manages undo stack and session state
  
- `processor.py` - Core image processing (no UI imports)
  - `ImagePipeline` class orchestrates transformations
  - `process_one()` worker processes individual images
  - `run_batch()` manages parallel execution via `ThreadPoolExecutor`
  - `process_preview()` renders live preview with caching
  - Transform functions: `strip_metadata()`, `trim_image()`, `apply_watermark()`
  
- `cli.py` - Command-line interface
  - Wraps `run_batch()` for headless batch processing
  - Supports all processor options via command-line arguments
  - Enables automation and scripting workflows

- `profiles.json` - Preset user configurations
  - Stores saved batch processing settings
  - Loaded via dropdown in GUI

## Architecture Principles

1. **Strict Separation**: No UI logic in `processor.py` — enables testing and CLI usage
2. **Threading**: GUI never blocks main thread; uses `self.after()` for thread-safe updates
3. **Contracts**: `run_batch()` returns list of output paths (required for undo functionality)
4. **Caching**: Preview uses global `_PREVIEW_CACHE` keyed by filepath + options hash
5. **Error Handling**: Errors logged and shown via messagebox in main thread only

## Key Patterns When Contributing

**Adding a new transform:**
1. Implement in `processor.py` as a pure function
2. Add UI widget in `app.py`
3. Extract value in `gather_options()` and pass to processor
4. Update `ImagePipeline.process_base()` or `.process_overlays()`
5. If affects preview, update `process_preview()` cache key generation

**Modifying file return values:**
- `run_batch()` **must** return `list[str]` (output paths) — undo depends on this
- `ImagePipeline.get_output_path()` returns path string for each image
- Changing these signatures breaks undo and CLI output tracking

**Threading safety:**
```python
# ✓ Safe: Use self.after() for UI updates from worker threads
progress_cb = lambda c, t: self.after(0, lambda: self.progress.set(c))

# ✗ Unsafe: Never update Tkinter directly from background thread
def task():
    result = process_image()
    self.label.config(text=result)  # WRONG!
```
- `profiles.json` - Predefined processing profiles
- `tests/` - Unit tests
- `requirements.txt` - Python dependencies

## Key Principles

1. **Separation of Concerns**: Keep UI logic in `app.py` and image processing in `processor.py`
2. **Non-blocking UI**: Use threading for long-running tasks
3. **Undo Stack**: Maintain the undo stack for batch operations
4. **Supported Formats**: Update `SUPPORTED_EXT` when adding format support
5. **Options Dict**: Pass options through the `options` dictionary consistently

## Adding Features

### Adding a new image processing option:

1. Define the option handling in `processor.process_one()`
2. Add UI controls in `app.py` (typically in `_build_ui()`)
3. Include the option in `gather_options()`
4. Update preview to show the effect in real-time
5. Add tests in `tests/test_processor.py`
6. Document in README.md

### Adding support for new file formats:

1. Verify PIL/Pillow supports the format
2. Add extension to `SUPPORTED_EXT` in `processor.py`
3. Update `_pil_format_for()` if needed
4. Test with sample files
5. Document in README.md

## Documentation

- Keep README.md up-to-date with features
- Add docstrings to new functions
- Update CHANGELOG.md for significant changes
- Comment complex algorithms

## Security

- Never commit sensitive information (API keys, credentials)
- Review the SECURITY.md policy
- Report vulnerabilities privately (see SECURITY.md)

## Licensing

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Questions? Open an issue or discussion. Happy contributing!
