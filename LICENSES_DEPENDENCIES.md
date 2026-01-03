# Licenses - Third-Party Dependencies

This document lists all third-party dependencies used by **pyImg2ImgConvert** along with their licenses.

## Overview

pyImg2ImgConvert is licensed under the **MIT License** (see [LICENSE](LICENSE)).

The following third-party packages are used in this project:

---

## Direct Dependencies

### 1. Pillow (PIL)
- **Version**: >= 12.0.0
- **Purpose**: Image processing library for loading, manipulating, and saving images
- **License Type**: HPND (Historical Permission Notice and Disclaimer License)
- **License**: [HPND License](https://opensource.org/licenses/HPND)
- **Repository**: https://github.com/python-pillow/Pillow
- **Homepage**: https://pillow.readthedocs.io/

### 2. tkinterdnd2
- **Version**: >= 0.4.3
- **Purpose**: Drag-and-drop support for Tkinter GUI
- **License Type**: Python Software Foundation License (PSF) / BSD-like
- **License**: [PSF License](https://opensource.org/licenses/Python-2.0)
- **Repository**: https://github.com/pmgagne/tkinterdnd2
- **Homepage**: https://tkinterdnd.readthedocs.io/

### 3. pillow-heif
- **Version**: >= 0.13.0
- **Purpose**: Support for HEIC/HEIF image formats (used with Pillow)
- **License Type**: Apache License 2.0
- **License**: [Apache 2.0 License](https://opensource.org/licenses/Apache-2.0)
- **Repository**: https://github.com/bigcat88/pillow_heif
- **Homepage**: https://pypi.org/project/pillow-heif/

### 4. requests
- **Version**: >= 2.31.0
- **Purpose**: HTTP library (reserved for future network features)
- **License Type**: Apache License 2.0
- **License**: [Apache 2.0 License](https://opensource.org/licenses/Apache-2.0)
- **Repository**: https://github.com/psf/requests
- **Homepage**: https://requests.readthedocs.io/

---

## Transitive Dependencies

### Core Image Processing
- **certifi** — SSL certificate verification (dependency of requests)
  - License: Mozilla Public License 2.0 (MPL 2.0)
  
- **charset-normalizer** — Character encoding detection (dependency of requests)
  - License: MIT License

- **idna** — Internationalized domain names (dependency of requests)
  - License: BSD License

- **urllib3** — HTTP client (dependency of requests)
  - License: MIT License

- **piexif** — EXIF metadata handling (dependency of pillow-heif)
  - License: MIT License

---

## Compatibility Notes

- **JPEG Support**: Handled by Pillow's built-in JPEG codec
- **PNG Support**: Handled by Pillow's built-in PNG codec
- **WEBP Support**: Handled by Pillow's built-in WEBP codec (requires libwebp system library)
- **HEIC/HEIF Support**: Provided by pillow-heif (requires libheif system library)
- **TIFF, BMP, ICO, PDF**: Handled by Pillow

---

## License Compliance

All dependencies are compatible with the MIT License under which pyImg2ImgConvert is released:
- **MIT License**: Permissive, allows commercial and private use
- **Apache 2.0**: Permissive, allows commercial and private use
- **HPND**: Permissive, allows commercial and private use
- **PSF License**: Permissive, allows commercial and private use
- **BSD License**: Permissive, allows commercial and private use
- **MPL 2.0**: Copyleft at file level, compatible for inclusion

### No GPL or AGPL dependencies
This project does not use any GPL or AGPL-licensed packages, keeping licensing obligations minimal.

---

## Installing Dependencies

To install all dependencies, run:
```bash
pip install -r requirements.txt
```

To verify installed versions:
```bash
pip list
```

---

## Reporting License Issues

If you believe there is a license compliance issue with any dependency, please:
1. Review [SECURITY.md](SECURITY.md) for responsible disclosure guidelines
2. Contact the maintainers through the project's issue tracker with details

---

## Additional Resources

- [Open Source Initiative](https://opensource.org/licenses/) — Official license definitions
- [SPDX License List](https://spdx.org/licenses/) — Standardized license identifiers
- [Choose a License](https://choosealicense.com/) — License selection guidance
- [Software Heritage](https://www.softwareheritage.org/) — Software archive and licensing database
