"""
Background removal module using rembg and Gradio.
Pure Python - no Tkinter imports to keep UI decoupled from logic.
"""

import os
import logging
from pathlib import Path
from PIL import Image
import rembg
from rembg import new_session
import gradio as gr

logger = logging.getLogger(__name__)

# Model cache directory
CACHE_DIR = Path.home() / ".cache" / "pyimg2imgconvert" / "rembg"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Default model
DEFAULT_MODEL = "u2net"


def get_available_models():
    """
    Returns list of available rembg models.
    Models are downloaded on first use and cached locally.
    """
    try:
        # rembg provides these standard models
        models = [
            "u2net",
            "u2netp",
            "u2net_human_seg",
            "u2net_cloth_seg",
            "siluette",
            "isnet-general-use",
            "isnet-anime"
        ]
        return models
    except Exception as e:
        logger.error(f"Failed to get available models: {e}")
        return [DEFAULT_MODEL]


def remove_background(
    image_path: str,
    output_path: str,
    model_name: str = DEFAULT_MODEL,
    progress_callback=None
) -> str:
    """
    Remove background from image using rembg.
    
    Args:
        image_path: Path to input image
        output_path: Path to save output PNG
        model_name: Name of rembg model to use
        progress_callback: Optional callback function for progress updates
        
    Returns:
        Path to output image
        
    Raises:
        FileNotFoundError: If input image not found
        ValueError: If image format not supported
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Input image not found: {image_path}")
    
    try:
        # Load input image
        if progress_callback:
            progress_callback("Loading image...")
        
        input_img = Image.open(image_path)
        
        # Convert to RGB if needed (rembg works best with RGB/RGBA)
        if input_img.mode not in ("RGB", "RGBA"):
            input_img = input_img.convert("RGB")
        
        # Remove background using rembg with specified model
        if progress_callback:
            progress_callback("Removing background (this may take a moment)...")
        
        # Create session with specified model
        session = new_session(model_name)
        
        # Use rembg's remove function with the session
        output_img = rembg.remove(
            input_img,
            session=session,
            alpha_matting=False
        )
        
        # Ensure output is RGBA for transparency support
        if output_img.mode != "RGBA":
            output_img = output_img.convert("RGBA")
        
        # Create output directory if needed
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Save as PNG (preserves transparency)
        if progress_callback:
            progress_callback("Saving PNG...")
        
        output_img.save(output_path, "PNG", quality=95)
        
        logger.info(f"Background removed: {image_path} -> {output_path}")
        
        if progress_callback:
            progress_callback("Complete!")
        
        return output_path
        
    except Exception as e:
        logger.error(f"Background removal failed: {e}")
        raise


def create_gradio_interface():
    """
    Creates a Gradio interface for background removal.
    Can be used as a standalone web interface.
    """
    def process_image(image, model_name):
        """Process image and return result"""
        import tempfile
        
        if image is None:
            return None, "No image provided"
        
        try:
            # Create temporary output path
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                output_path = tmp.name
            
            # Process image
            remove_background(image, output_path, model_name)
            
            # Load and return result
            result = Image.open(output_path)
            return result, "✓ Background removed successfully"
            
        except Exception as e:
            return None, f"✗ Error: {str(e)}"
    
    # Create Gradio interface
    interface = gr.Interface(
        fn=process_image,
        inputs=[
            gr.Image(type="pil", label="Upload Image"),
            gr.Dropdown(
                choices=get_available_models(),
                value=DEFAULT_MODEL,
                label="Select Model"
            )
        ],
        outputs=[
            gr.Image(label="Result"),
            gr.Textbox(label="Status", interactive=False)
        ],
        title="Background Removal",
        description="Remove background from images using AI",
        allow_flagging="never"
    )
    
    return interface


def launch_gradio_server(share=False):
    """
    Launch Gradio server for background removal.
    
    Args:
        share: If True, creates shareable public link
    """
    interface = create_gradio_interface()
    interface.launch(share=share)
