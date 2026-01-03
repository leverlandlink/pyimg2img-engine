import argparse
import os
import sys
import logging
import glob
from processor import run_batch, SUPPORTED_EXT

def parse_args():
    parser = argparse.ArgumentParser(
        description="Batch process images: convert, resize, watermark, and rename."
    )

    # Input/Output
    parser.add_argument(
        "inputs", 
        nargs="+", 
        help="Input files or glob patterns (e.g., *.jpg)"
    )
    parser.add_argument(
        "-o", "--output", 
        required=True, 
        help="Output directory"
    )
    
    # Format & Quality
    parser.add_argument(
        "-f", "--format", 
        choices=["jpg", "jpeg", "png", "webp", "tiff", "bmp", "ico", "pdf"],
        help="Target output format"
    )
    parser.add_argument(
        "-q", "--quality", 
        type=int, 
        default=95,
        help="Quality for JPG/WEBP (1-100, default: 95)"
    )

    # Transformations
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--resize", 
        nargs=2, 
        type=int, 
        metavar=("W", "H"),
        help="Resize to fixed dimensions (e.g., --resize 800 600)"
    )
    group.add_argument(
        "--scale", 
        type=float, 
        help="Scale by percentage (e.g., 0.5 for 50%%)"
    )
    
    parser.add_argument(
        "--trim", 
        action="store_true", 
        help="Trim background color"
    )
    parser.add_argument(
        "--strip-metadata", 
        action="store_true", 
        help="Remove EXIF metadata"
    )

    # Watermark
    wm_group = parser.add_argument_group("Watermark Options")
    wm_group.add_argument(
        "--watermark", 
        help="Path to watermark image file"
    )
    wm_group.add_argument(
        "--watermark-text", 
        help="Text string for watermark"
    )
    wm_group.add_argument(
        "--watermark-opacity", 
        type=int, 
        default=128,
        help="Opacity (0-255, default: 128)"
    )
    wm_group.add_argument(
        "--watermark-position",
        choices=["bottom-right", "bottom-left", "top-right", "top-left", "center"],
        default="bottom-right",
        help="Position of watermark"
    )
    
    # Renaming
    rename_group = parser.add_argument_group("Renaming Options")
    rename_group.add_argument(
        "--rename-mode", 
        choices=["none", "prefix", "sequential", "pattern"], 
        default="none",
        help="Renaming mode"
    )
    rename_group.add_argument(
        "--prefix", 
        default="", 
        help="Prefix for 'prefix' mode or custom patterns"
    )
    rename_group.add_argument(
        "--pattern", 
        default="{n}_{original}", 
        help="Pattern string for 'pattern' mode (vars: {original}, {n}, {width}, {height})"
    )

    # Execution
    parser.add_argument(
        "--dry-run", 
        action="store_true", 
        help="Simulate run without writing files"
    )
    parser.add_argument(
        "--no-parallel", 
        action="store_true", 
        help="Disable parallel processing"
    )
    parser.add_argument(
        "-v", "--verbose", 
        action="store_true", 
        help="Enable verbose logging"
    )

    return parser.parse_args()


def gather_files(inputs):
    files = []
    for pat in inputs:
        # Expand glob if user shell didn't (e.g. windows cmd, or quoted glob)
        # glob.glob handles both exact paths and patterns
        expanded = glob.glob(pat, recursive=True) if "*" in pat else [pat]
        
        for p in expanded:
            if os.path.isdir(p):
                for root, _, filenames in os.walk(p):
                    for f in filenames:
                        if f.lower().endswith(SUPPORTED_EXT):
                            files.append(os.path.join(root, f))
            elif os.path.isfile(p) and p.lower().endswith(SUPPORTED_EXT):
                files.append(p)
                
    # Remove duplicates
    return sorted(list(set(files)))


def main():
    args = parse_args()
    
    # Setup logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='[%(levelname)s] %(message)s'
    )
    
    files = gather_files(args.inputs)
    if not files:
        print("No valid image files found.")
        sys.exit(1)
        
    print(f"Found {len(files)} files.")
    
    # Map args to processor options
    options = {}
    
    if args.format:
        options["format"] = args.format
        
    if args.quality:
        options["quality"] = args.quality
        
    if args.resize:
        options["resize"] = tuple(args.resize)
    elif args.scale:
        options["scale"] = args.scale
        
    if args.trim:
        options["trim"] = True
        
    if args.strip_metadata:
        options["strip_metadata"] = True
        
    # Watermark
    if args.watermark:
        options["watermark_source"] = args.watermark
        options["watermark_type"] = "image"
    elif args.watermark_text:
        options["watermark_source"] = args.watermark_text
        options["watermark_type"] = "text"
        
    if "watermark_source" in options:
        options["watermark_opacity"] = args.watermark_opacity
        options["watermark_position"] = args.watermark_position
        
    # Renaming
    options["rename_mode"] = args.rename_mode
    options["filename_prefix"] = args.prefix
    options["filename_pattern"] = args.pattern
    
    options["dry_run"] = args.dry_run

    # Run
    def progress_cb(current, total):
        # clear line
        sys.stdout.write(f"\rProcessing: {current}/{total}")
        sys.stdout.flush()

    print(f"Output directory: {args.output}")
    if args.dry_run:
        print("--- DRY RUN (no files will be written) ---")

    try:
        results = run_batch(
            files, 
            args.output, 
            options, 
            parallel=not args.no_parallel,
            progress_cb=progress_cb
        )
        print("\nDone.")
        print(f"Successfully processed {len(results)} files.")
        
    except Exception as e:
        print(f"\nError: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
