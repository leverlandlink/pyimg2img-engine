# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in pyImg2ImgConvert, please **do not** open a public issue. Instead, please report it responsibly by:

1. **Emailing the maintainers** with a detailed description of the vulnerability
2. **Include proof of concept** if applicable
3. **Allow time for a fix** before public disclosure (typically 90 days)

## Security Considerations

### Image Processing
- All image processing is done using PIL (Pillow), a well-maintained library
- EXIF data stripping removes potentially sensitive metadata from images
- Images are processed in memory and temporary files are cleaned up

### File Handling
- Input files are validated before processing
- Output file paths are sanitized to prevent directory traversal attacks
- File extensions are restricted to supported formats

### Metadata Safety
- When "Remove EXIF Data" is enabled, all metadata is stripped from images
- Watermarks are applied in-memory without creating temporary files
- The `strip_metadata()` function creates a clean copy of image data

### Font Handling
- Custom fonts (TTF files) are loaded only when explicitly selected by the user
- If a font file is invalid or missing, the application falls back to default system fonts
- Font paths are not validated for absolute security; users should only select trusted font files

## Best Practices

1. **Keep dependencies updated**: Regularly run `pip install --upgrade -r requirements.txt`
2. **Monitor advisories**: Watch for security updates in PIL/Pillow, tkinterdnd2, and pillow-heif
3. **Validate input files**: Only process images from trusted sources
4. **Output folder permissions**: Ensure output folders have appropriate file system permissions
5. **Dry Run mode**: Use "Dry Run" mode to test batch operations before processing

## Supported Python Versions

- Python 3.8+
- Compatibility is maintained for the last 3 minor Python versions

## Dependencies Security

All dependencies are open-source and regularly maintained:
- **Pillow**: Image processing library (actively maintained)
- **tkinterdnd2**: Drag-and-drop support for Tkinter
- **pillow-heif**: HEIC/HEIF image format support

## Future Security Enhancements

- [ ] Add hash verification for output files
- [ ] Add option for encrypted output archives
- [ ] Implement secure temporary file cleanup
- [ ] Add digital signature support for watermarks

---

Thank you for helping keep pyImg2ImgConvert secure!
