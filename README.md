# Image Batch Tool

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![Code style: PEP8](https://img.shields.io/badge/Code%20style-PEP8-brightgreen.svg)](https://www.python.org/dev/peps/pep-0008/)

A powerful, user-friendly Python application for batch processing images with a clean Tkinter GUI.

**⚠️ Security**: See [SECURITY.md](SECURITY.md) for security policy and best practices.

## Features

- **Batch Conversion**: Convert between JPG, PNG, WEBP, TIFF, BMP, HEIC, HEIF, AVIF, ICO, and more.
- **Resize & Scale**: Resize to fixed dimensions or scale by percentage.
- **Watermarking**: 
  - Apply image watermarks with adjustable opacity, position, and scaling.
  - Add text watermarks with custom fonts, sizes, and colors.
- **Metadata Management**: Strip EXIF metadata for privacy.
- **Trimming**: Auto-trim background color from images.
- **Live Preview**: See changes in real-time before processing.
- **Parallel Processing**: Fast execution using multi-threading (optional).
- **Profiles**: Save and load your favorite processing settings.
- **Dry Run**: Test your batch settings without writing files.
- **Smart Output Folder**: Automatically set output folder to source location (user can override).
- **File Renaming**: 
  - Keep original names with indexed numbering
  - Add custom prefixes to filenames
  - Use sequential numbering only
- **Session Management**: Reset and start a fresh session with one click.

## Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/mylocat09/pyImg2ImgConvert.git
    cd pyImg2ImgConvert
    ```

2.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

    *Note: macOS/Linux users usually need to install `python3-tk` via their package manager (e.g., `brew install python-tk` or `sudo apt install python3-tk`).*

## Usage

### GUI Application

1.  **Start the application**:
    ```bash
    python app.py
    ```

2.  **Drag & Drop**: Drop images or folders onto the left panel.

3.  **Configure Settings**: 
    - **Quick Convert**: Click a format button (JPG, PNG, WEBP, etc.) to set the output format instantly.
    - **Profile**: Alternatively, load a saved profile from the dropdown to apply preset settings.
    - **Info**: View the format and size of the dropped image in the info panel.
    - **Output**: The output folder is automatically set to the source folder. You can change it by clicking "Select Output Folder..." or it will prompt you during batch runs.

4.  **Set Processing Options**:
    - **Resize**: Choose "Dimensions" for fixed size or "Scale %" for percentage scaling.
    - **Rename Options**: Configure how output files should be named:
      - **Keep Original Names**: Maintains original filename with sequential index prefix (e.g., `001_photo.jpg`)
      - **Add Prefix**: Prepends custom prefix to filename (e.g., `001_processed_photo.jpg`)
      - **Sequential Number Only**: Uses only the sequential number (e.g., `001.jpg`)
    - **Watermark**: Select "Image", "Text", or "None" and configure as needed.
    - **Trim**: Check to auto-trim background color.
    - **Remove EXIF Data**: Check to strip metadata.
    - **Parallel Processing**: Check to use multi-threading for faster processing.
    - **Dry Run**: Check to test without writing files.

5.  **Preview**: Verify the transformations in the live preview pane (updates as you change settings).

6.  **Run**: Click "Run Batch" to process all loaded images with your configured settings.

7.  **Manage Sessions**:
    - **Undo Last Run**: Removes files from the last batch operation.
    - **Reset Session**: Clear all files, options, and console to start fresh.

### Command-Line Interface (Headless)

Process images without the GUI using `cli.py`:

```bash
# Basic conversion
python cli.py *.jpg -o output/ -f png

# Resize to specific dimensions
python cli.py images/ -o resized/ --resize 800 600

# Scale by percentage
python cli.py *.png -o scaled/ --scale 0.5

# Add image watermark
python cli.py *.jpg -o watermarked/ --watermark watermark.png --watermark-opacity 200

# Add text watermark
python cli.py *.jpg -o watermarked/ --watermark-text "© 2025" --watermark-font Arial.ttf --watermark-font-size 50

# Strip metadata and trim
python cli.py *.jpg -o processed/ --strip-metadata --trim

# Multiple transformations with quality
python cli.py *.jpg -o output/ -f jpg -q 85 --resize 1024 768 --strip-metadata --watermark-text "Copyright" --watermark-opacity 128

# Parallel processing (automatic by default)
python cli.py images/ -o output/ -f webp --parallel

# Dry run (test without writing files)
python cli.py *.jpg -o output/ -f png --dry-run
```

**CLI Features:**
- All image processing options available as command-line arguments
- Support for glob patterns (e.g., `*.jpg`, `images/**/*.png`)
- Parallel processing enabled by default
- Progress reporting
- Error handling and logging

## Tips

### Output & File Naming
- **Auto Output Folder**: When you load images, the output folder automatically defaults to the source folder. You can override this by selecting a different folder.
- **File Renaming**: Choose from three naming schemes:
  - *Original Names*: Keep filenames with indexed prefix (`001_original.jpg`)
  - *With Prefix*: Add custom prefix before filename (`001_final_original.jpg`)
  - *Sequential Only*: Simple sequential numbering (`001.jpg`, `002.jpg`, etc.)

### Watermarking Options
- **Image Watermark**: Select an image file (PNG with transparency recommended), then adjust opacity, position, and scale.
- **Text Watermark**: Enter custom text, select a TrueType font file (optional), adjust font size, color, and opacity.
  - Font Size: Leave blank to auto-calculate based on image height, or specify a size in pixels.
  - Color: Click "Color..." to pick a color from the color picker.
  - Position: Choose from `bottom-right`, `bottom-left`, `top-right`, `top-left`, or `center`.
- **Opacity**: Adjust from 0 (transparent) to 255 (opaque).

### Other Options
- **Hover**: Hover over buttons to see tooltips explaining their function.
- **EXIF**: Click "View EXIF" to see metadata in the image.
- **Parallel Processing**: Enable to speed up batch processing with multi-threading.
- **Dry Run**: Test your batch settings without actually writing files to disk.
- **Session Management**: Use "Reset Session" to clear all files, options, and start fresh.

## Development

- **Run Tests**:
  ```bash
  python -m unittest discover tests
  ```

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on:
- Reporting bugs
- Suggesting enhancements
- Setting up development environment
- Submitting pull requests

## Security

Please report security vulnerabilities responsibly. See [SECURITY.md](SECURITY.md) for details.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

### Third-Party Licenses

All third-party dependencies are compatible with the MIT License. For a complete list of dependencies and their licenses, see [LICENSES_DEPENDENCIES.md](LICENSES_DEPENDENCIES.md).

You can also view dependency information directly in the application:
1. Click **"Dependencies & Licenses"** button in the Live Preview section
2. Review all direct and transitive dependencies
3. Access license URLs and repository links

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history and changes.

---

**Built with ❤️ using Python, Tkinter, and Pillow**
