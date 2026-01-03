# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **Command-Line Interface (CLI)**: Headless batch processing via `cli.py`
  - All processor options available as command-line arguments
  - Supports glob patterns for input files
  - Enables automation and scripting workflows
- **Status Bar**: Bottom status bar showing app state and GitHub link
- **Smart Output Folder**: Automatically sets output folder to source location (user can override)
- **File Renaming Options**: 
  - Keep original names with indexed prefix
  - Add custom filename prefix
  - Sequential numbering only
  - Custom pattern support with `{original}`, `{n}`, `{width}`, `{height}` placeholders
- **Session Management**: 
  - Reset Session button to clear all files, options, and console
  - Improved session tracking with auto-output folder logic
- Text watermarking with custom fonts, sizes, and colors
- Color picker for text watermark customization
- Font selection dialog for custom TrueType fonts
- Watermark position options (top-left, top-right, bottom-left, bottom-right, center)
- Support for HEIC, HEIF, AVIF, ICO formats
- Dry Run mode for testing batch operations without writing files
- Optional parallel processing toggle
- Remove EXIF Data checkbox for privacy
- Live preview refresh when changing settings

### Changed
- Updated README with comprehensive feature documentation including new renaming and output folder features
- Improved UI with Rename Options section below Output Folder
- Enhanced Actions section with Reset Session button
- Improved watermarking UI with separate Image/Text modes
- Enhanced preview pane with real-time updates
- **CONTRIBUTING.md** now documents strict two-layer architecture and threading patterns

### Fixed
- Font size calculation for text watermarks
- Watermark opacity scaling
- EXIF data handling in preview

## [0.1.0] - 2025-12-20

### Added
- Initial release
- Batch image conversion between multiple formats
- Resize and scale options
- Image watermarking with adjustable opacity and positioning
- Metadata stripping (EXIF removal)
- Image trimming (background color removal)
- Live preview functionality
- Parallel processing for batch operations
- Profile system for saving/loading presets
- Drag and drop interface
- Undo functionality for batch operations

---

## Future Roadmap

- [ ] Advanced color correction options
- [ ] Batch text overlay with templates
- [ ] Output format optimization profiles
- [ ] Integration with cloud storage services
- [ ] Animated GIF support
- [ ] Thumbnail generation with templates
- [ ] Performance improvements for large batches
- [ ] GUI themes beyond ttkbootstrap
