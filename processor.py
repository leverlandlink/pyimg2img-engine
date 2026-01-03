import os
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageColor
from PIL.ExifTags import TAGS
import pillow_heif

pillow_heif.register_heif_opener()

logger = logging.getLogger(__name__)


SUPPORTED_EXT = (
    ".jpg", ".jpeg", ".png", ".webp", ".tiff", ".bmp", 
    ".heic", ".heif", ".avif", ".ico", ".tga", ".cur", ".pcx", ".ppm", ".pdf"
)

# Global cache for preview
# Structure: {path: str, mtime: float, base_options_key: str, image: Image.Image}
_PREVIEW_CACHE = {}


def strip_metadata(img: Image.Image) -> Image.Image:
    data = list(img.getdata())
    clean = Image.new(img.mode, img.size)
    clean.putdata(data)
    return clean


def trim_image(img: Image.Image) -> Image.Image:
    bg = Image.new(img.mode, img.size, img.getpixel((0, 0)))
    diff = ImageChops.difference(img, bg)
    bbox = diff.getbbox()
    return img.crop(bbox) if bbox else img


def apply_watermark(img: Image.Image, watermark_source: str, opacity: int = 128, **kwargs) -> Image.Image:
    wm_type = kwargs.get("watermark_type", "image")
    
    base = img.convert("RGBA")
    layer = Image.new("RGBA", base.size)
    
    if wm_type == "text":
        draw = ImageDraw.Draw(layer)
        text = watermark_source
        
        # Determine font size
        if "watermark_font_size" in kwargs and kwargs["watermark_font_size"]:
             font_size = int(kwargs["watermark_font_size"])
        else:
             font_size = int(img.height * 0.05) # Default to 5% of height
        
        # Load font
        font_path = kwargs.get("watermark_font")
        try:
            if font_path and os.path.isfile(font_path):
                font = ImageFont.truetype(font_path, font_size)
            else:
                # Default fallback
                font = ImageFont.truetype("arial.ttf", font_size)
        except IOError:
            font = ImageFont.load_default()
            
        # Helper to get text size
        bbox = draw.textbbox((0, 0), text, font=font)
        wm_width = bbox[2] - bbox[0]
        wm_height = bbox[3] - bbox[1]
        
        # Determine position
        padding = kwargs.get("watermark_padding", 20)
        position = kwargs.get("watermark_position", "bottom-right")
        x, y = 0, 0
        
        if position == "bottom-right":
            x = base.width - wm_width - padding
            y = base.height - wm_height - padding
        elif position == "bottom-left":
            x = padding
            y = base.height - wm_height - padding
        elif position == "top-right":
            x = base.width - wm_width - padding
            y = padding
        elif position == "top-left":
            x = padding
            y = padding
        elif position == "center":
            x = (base.width - wm_width) // 2
            y = (base.height - wm_height) // 2
            
        # Draw text
        wm_color = kwargs.get("watermark_color", "#FFFFFF")
        try:
             rgb = ImageColor.getrgb(wm_color)
             fill_color = rgb + (opacity,)
        except (ValueError, ImportError):
             fill_color = (255, 255, 255, opacity)

        draw.text((x, y), text, font=font, fill=fill_color)
        
        return Image.alpha_composite(base, layer)

    # IMAGE MODE
    watermark = Image.open(watermark_source).convert("RGBA")

    if watermark.width == 0 or watermark.height == 0:
        return img

    # Scale watermark
    wm_scale = kwargs.get("watermark_scale", 0.25)
    scale = (img.width * wm_scale) / watermark.width
    new_size = (max(1, int(watermark.width * scale)), max(1, int(watermark.height * scale)))
    watermark = watermark.resize(new_size, Image.LANCZOS)

    # Apply opacity
    alpha = watermark.split()[-1].point(lambda p: int(p * (opacity / 255)))
    watermark.putalpha(alpha)

    # Position watermark
    padding = kwargs.get("watermark_padding", 20)
    position = kwargs.get("watermark_position", "bottom-right")
    
    x, y = 0, 0
    if position == "bottom-right":
        x = base.width - watermark.width - padding
        y = base.height - watermark.height - padding
    elif position == "bottom-left":
        x = padding
        y = base.height - watermark.height - padding
    elif position == "top-right":
        x = base.width - watermark.width - padding
        y = padding
    elif position == "top-left":
        x = padding
        y = padding
    elif position == "center":
        x = (base.width - wm_width) // 2
        y = (base.height - wm_height) // 2
        
    layer.paste(watermark, (x, y), watermark)
    return Image.alpha_composite(base, layer)


class ImagePipeline:
    def __init__(self, options):
        self.options = options

    def process_base(self, img: Image.Image) -> Image.Image:
        """
        Apply base transformations (strip metadata, trim, resize).
        These operations are candidates for caching in preview.
        """
        img = img.convert("RGBA")

        if self.options.get("strip_metadata"):
            img = strip_metadata(img)

        if self.options.get("trim"):
            img = trim_image(img)

        if self.options.get("resize"):
            size = tuple(self.options["resize"]) if isinstance(self.options["resize"], (list, tuple)) else self.options["resize"]
            img = img.resize(size, Image.LANCZOS)

        if self.options.get("scale"):
            img = img.resize((int(img.width * self.options["scale"]), int(img.height * self.options["scale"])), Image.LANCZOS)
            
        return img
    
    def process_overlays(self, img: Image.Image) -> Image.Image:
        """
        Apply overlays (watermarks).
        """
        if self.options.get("watermark_source"):
            img = apply_watermark(
                img, 
                self.options["watermark_source"], 
                opacity=self.options.get("watermark_opacity", 200),
                watermark_type=self.options.get("watermark_type", "image"),
                watermark_scale=self.options.get("watermark_scale", 0.25),
                watermark_position=self.options.get("watermark_position", "bottom-right"),
                watermark_font=self.options.get("watermark_font"),
                watermark_font_size=self.options.get("watermark_font_size"),
                watermark_color=self.options.get("watermark_color")
            )
        return img

    def process_image(self, img: Image.Image) -> Image.Image:
        """
        Apply all configured transformations to the image.
        """
        img = self.process_base(img)
        img = self.process_overlays(img)
        return img

    def get_output_path(self, input_path: str, output_dir: str, index: int, img: Image.Image = None) -> str:
        name = os.path.splitext(os.path.basename(input_path))[0]
        out_ext = str(self.options.get("format", "png")).lower()
        out_ext = "jpg" if out_ext == "jpeg" else out_ext
        
        # Handle rename options
        rename_mode = self.options.get("rename_mode", "none")
        prefix = self.options.get("filename_prefix", "")
        pattern = self.options.get("filename_pattern", "{n}_{original}")
        
        if rename_mode == "prefix":
            new_name = f"{index:03}_{prefix}{name}.{out_ext}"
        elif rename_mode == "sequential":
            new_name = f"{index:03}.{out_ext}"
        elif rename_mode == "pattern":
            # Custom pattern
            # Available vars: original, n, width, height
            w, h = (img.width, img.height) if img else (0, 0)
            try:
                # Simple format
                new_name_base = pattern.format(
                    original=name,
                    n=f"{index:03}",
                    width=w,
                    height=h
                )
                new_name = f"{new_name_base}.{out_ext}"
            except Exception as e:
                logger.error(f"Pattern error: {e}")
                new_name = f"{index:03}_{name}.{out_ext}"
        else:
            new_name = f"{index:03}_{prefix}{name}.{out_ext}" if prefix else f"{index:03}_{name}.{out_ext}"
        
        return os.path.join(output_dir, new_name)

    def save_image(self, img: Image.Image, output_path: str):
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Determine format from extension
        ext = os.path.splitext(output_path)[1][1:] # get extension without dot
        pil_fmt = _pil_format_for(ext)

        save_kwargs = {}
        if pil_fmt in ("JPEG", "WEBP"):
            save_kwargs["quality"] = self.options.get("quality", 95)
        elif pil_fmt == "PNG":
            save_kwargs["optimize"] = True

        if pil_fmt == "JPEG":
            if img.mode in ("RGBA", "LA") or "transparency" in img.info:
                background = Image.new("RGB", img.size, (255, 255, 255))
                background.paste(img.convert("RGBA"), mask=img.convert("RGBA").split()[-1])
                save_img = background
            else:
                save_img = img.convert("RGB")
        else:
            save_img = img

        save_img.save(output_path, pil_fmt, **save_kwargs)


def _pil_format_for(ext: str) -> str:
    mapping = {
        "jpg": "JPEG",
        "jpeg": "JPEG",
        "png": "PNG",
        "webp": "WEBP",
        "tiff": "TIFF",
        "tif": "TIFF",
        "tif": "TIFF",
        "bmp": "BMP",
        "ico": "ICO",
        "pdf": "PDF",
    }
    return mapping.get(ext.lower(), ext.upper())


def process_one(task):
    path, output, options, index = task
    
    pipeline = ImagePipeline(options)
    
    # Process
    img = Image.open(path)
    processed_img = pipeline.process_image(img)
    
    # Determine path
    out_path = pipeline.get_output_path(path, output, index, processed_img)
    
    if options.get("dry_run"):
        return out_path

    # Save
    pipeline.save_image(processed_img, out_path)
    
    return out_path


def run_batch(files, output, options, parallel=True, progress_cb=None):
    tasks = [(f, output, options, i) for i, f in enumerate(files, 1)]
    results = []

    if progress_cb is None:
        def progress_cb(_current, _total):
            return

    if parallel:
        with ThreadPoolExecutor() as exe:
            futures = {exe.submit(process_one, t): t for t in tasks}
            total = len(futures)
            completed = 0
            for fut in as_completed(futures):
                try:
                    res = fut.result()
                    results.append(res)
                    completed += 1
                    logger.debug(f"Processed: {completed}/{total}")
                    progress_cb(completed, total)
                except Exception as e:
                    logger.error(f"Error processing file: {e}")
                    completed += 1
                    progress_cb(completed, total)
    else:
        total = len(tasks)
        for i, t in enumerate(tasks, 1):
            try:
                res = process_one(t)
                results.append(res)
                logger.debug(f"Processed: {i}/{total}")
                progress_cb(i, total)
            except Exception as e:
                logger.error(f"Error processing file: {e}")
                progress_cb(i, total)

    return results


def process_preview(path, options, max_preview_size=(800, 800)):
    global _PREVIEW_CACHE
    
    # Extract options that affect base image
    base_keys = ["resize", "scale", "trim", "strip_metadata"]
    base_options = {k: options.get(k) for k in base_keys}
    
    # Generate cache key components
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        mtime = 0
        
    # Serialize options for key
    # Using sorted string representation as simple hashable key
    opt_key = str(sorted(base_options.items()))
    
    # Check cache
    cached = _PREVIEW_CACHE.get(path)
    
    cache_hit = False
    img = None
    
    if cached:
        if cached["mtime"] == mtime and cached["base_options_key"] == opt_key:
            img = cached["image"]
            cache_hit = True
            logger.debug("Preview cache hit")
    
    pipeline = ImagePipeline(options)
    
    if not img:
        # Cache miss - load and process base
        logger.debug("Preview cache miss - reloading base")
        img = Image.open(path)
        
        # Pre-scale if too large to speed up preview processing (only on initial load)
        # Note: This pre-scaling is "baked in" to the cached image. 
        # If user changes resize options, we might be resizing a thumbnail, which is fast but might lose quality.
        # But for preview it's acceptable.
        if img.width > max_preview_size[0] or img.height > max_preview_size[1]:
            img.thumbnail(max_preview_size)
            
        img = pipeline.process_base(img)
        
        # Update cache
        _PREVIEW_CACHE[path] = {
            "mtime": mtime,
            "base_options_key": opt_key,
            "image": img.copy() # Store copy to avoid modification by overlays? 
                                # Actually apply_overlays usually returns new image or modifies copy.
                                # process_base returns new image usually (resize/crop).
                                # To be safe we should cache the result of process_base.
        }
    
    # Apply overlays to a copy of the base image
    # Note: process_overlays should treat input as read-only or copy it
    # Currently apply_watermark converts to RGBA and creates new layers, 
    # but let's encourage safety by passing copy if we think it might mutate.
    # PIL methods like resize/crop return copies. 
    # apply_watermark does `base = img.convert("RGBA")` which is a copy.
    # So we are safe to pass `img` directly if `apply_watermark` is well behaved.
    
    final_img = pipeline.process_overlays(img)
    return final_img

def read_exif(path):
    try:
        img = Image.open(path)
        out = {}
        
        # Try modern API first (works for HEIF/Pillow 10+)
        if hasattr(img, "getexif"):
            exif = img.getexif()
            if exif:
                for k, v in exif.items():
                    out[TAGS.get(k, k)] = v
                return out

        # Fallback for older Pillow or formats only supporting _getexif (mainly JPEG)
        if hasattr(img, "_getexif"):
            raw = img._getexif()
            if raw:
                for k, v in raw.items():
                    out[TAGS.get(k, k)] = v
                return out
                
        return out
    except Exception as e:
        print(f"EXIF error: {e}")
        return {}
