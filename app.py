import os
import json
import threading
import logging
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext, colorchooser
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinterdnd2 import TkinterDnD, DND_FILES
from PIL import Image, ImageTk

from processor import (
    run_batch,
    process_preview,
    read_exif,
    SUPPORTED_EXT
)

try:
    from bg_removal import (
        remove_background,
        get_available_models
    )
    HAS_BG_REMOVAL = True
except ImportError:
    HAS_BG_REMOVAL = False

# Custom logging handler to display messages in console
class TextWidgetHandler(logging.Handler):
    def __init__(self, text_widget):
        super().__init__()
        self.text_widget = text_widget

    def emit(self, record):
        msg = self.format(record)
        self.text_widget.config(state="normal")
        self.text_widget.insert("end", msg + "\n")
        self.text_widget.see("end")
        self.text_widget.config(state="disabled")
        self.text_widget.update_idletasks()



class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip_window = None
        self.widget.bind("<Enter>", self.show_tip)
        self.widget.bind("<Leave>", self.hide_tip)

    def show_tip(self, event=None):
        if self.tip_window or not self.text:
            return
        x, y, _, _ = self.widget.bbox("insert")
        x = x + self.widget.winfo_rootx() + 25
        y = y + self.widget.winfo_rooty() + 25
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify="left",
                         background="#ffffe0", relief="solid", borderwidth=1,
                         font=("tahoma", "8", "normal"))
        label.pack(ipadx=1)

    def hide_tip(self, event=None):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None

class ImageTool(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("Image Batch Tool")
        self.geometry("1200x700")
        self.minsize(900, 500)

        self.files = []
        self.options = {}
        self.undo_stack = []
        self.preview_img = None
        self.preview_img = None
        self.output_dir = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")
        self.auto_output_dir = True  # Flag to track if output was auto-set
        
        # New Options
        self.remove_exif = tk.BooleanVar(value=False)
        self.wm_font_path = tk.StringVar(value="")
        self.wm_font_size = tk.StringVar(value="")
        self.wm_color = tk.StringVar(value="#FFFFFF")
        
        # Rename options
        self.rename_mode = tk.StringVar(value="none")
        self.filename_prefix = tk.StringVar(value="")
        self.filename_pattern = tk.StringVar(value="{n}_{original}")

        self._build_ui()
        self._load_profiles()
        self._setup_logging()
        
        # Apply theme
        self.style = tb.Style(theme="cosmo")

    # ---------------- UI ---------------- #

    def _build_ui(self):
        # Status Bar Frame (Bottom)
        self.status_frame = ttk.Frame(self, relief=tk.SUNKEN, borderwidth=1)
        self.status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Status on left
        left_status = ttk.Frame(self.status_frame)
        left_status.pack(side=tk.LEFT, fill=tk.X, padx=5, pady=2)
        ttk.Label(left_status, text="Status:").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Label(left_status, textvariable=self.status_var, relief=tk.SUNKEN, padding=(5, 2)).pack(side=tk.LEFT)
        
        # GitHub link on right
        right_status = ttk.Frame(self.status_frame)
        right_status.pack(side=tk.RIGHT, padx=5, pady=2)
        github_label = ttk.Label(right_status, text="pyimg2imgconvert | github.com/mylocat09/pyImg2ImgConvert", foreground="blue", cursor="hand2")
        github_label.pack(side=tk.RIGHT)
        github_label.bind("<Button-1>", lambda e: self.open_github())
        ToolTip(github_label, "Open project on GitHub")
        
        # Main content frame
        main = ttk.Frame(self)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        # LEFT PANEL - Scrollable
        left_outer = ttk.Frame(main, width=480)
        left_outer.pack(side="left", fill="both", expand=False, padx=(0, 10))
        left_outer.pack_propagate(False)

        # Create a canvas with scrollbar for the left panel
        canvas = tk.Canvas(left_outer, highlightthickness=0, bg="white", width=460)
        scrollbar = ttk.Scrollbar(left_outer, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw", width=460)
        canvas.configure(yscrollcommand=scrollbar.set)

        # Mousewheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        left = scrollable_frame

        # Drop zone
        self.drop = ttk.Label(
            left,
            text="Drag images or folders here",
            relief="ridge",
            padding=20,
            width=45
        )
        self.drop.pack(pady=10, padx=10)
        self.drop.drop_target_register(DND_FILES)
        self.drop.dnd_bind("<<Drop>>", self.on_drop)

        # Open buttons
        open_frame = ttk.LabelFrame(left, text="Or Select Files")
        open_frame.pack(fill="x", pady=5)
        ttk.Button(open_frame, text="Open File(s)...", command=self.open_files).pack(fill="x", padx=5, pady=2)
        ttk.Button(open_frame, text="Open Folder...", command=self.open_folder).pack(fill="x", padx=5, pady=2)

        # Info
        self.info_var = tk.StringVar(value="No file loaded")
        ttk.Label(left, textvariable=self.info_var, relief="sunken", padding=5).pack(fill="x", pady=5)

        # Profile
        ttk.Label(left, text="Preset Profile").pack(anchor="w")
        self.profile_var = tk.StringVar()
        self.profile_box = ttk.Combobox(left, textvariable=self.profile_var)
        self.profile_box.pack(fill="x", pady=2)

        prof_btn_frame = ttk.Frame(left)
        prof_btn_frame.pack(fill="x", pady=2)
        btn = ttk.Button(prof_btn_frame, text="Load", command=self.load_profile)
        btn.pack(side="left", padx=2)
        ToolTip(btn, "Load settings from profiles.json")
        
        btn2 = ttk.Button(prof_btn_frame, text="Save as Profile", command=self.save_profile)
        btn2.pack(side="left", padx=2)
        ToolTip(btn2, "Save current settings as a new profile")

        # Quick Convert
        qc = ttk.LabelFrame(left, text="Quick Convert to")
        qc.pack(fill="x", pady=5)
        ToolTip(qc, "Click a format to instantly set conversion target\nOverrides profile settings")
        
        btn_frame = ttk.Frame(qc)
        btn_frame.pack(fill="x", expand=True)
        
        formats = ["JPG", "PNG", "WEBP", "TIFF", "BMP", "ICO", "PDF"]
        for i, fmt in enumerate(formats):
            b = ttk.Button(btn_frame, text=fmt, width=6, command=lambda f=fmt: self.set_quick_format(f))
            b.grid(row=0, column=i, padx=1)
            ToolTip(b, f"Set output format to {fmt}")
            
        self.format_var = tk.StringVar(value="Format: Default")
        ttk.Label(qc, textvariable=self.format_var).pack(pady=2)

        # Quality
        q_frame = ttk.LabelFrame(left, text="Quality (JPG/WEBP)")
        q_frame.pack(fill="x", pady=5)
        
        self.quality_var = tk.IntVar(value=95)
        
        q_inner = ttk.Frame(q_frame)
        q_inner.pack(fill="x", padx=10, pady=5)
        
        self.q_label = ttk.Label(q_inner, text="95")
        self.q_label.pack(side="right", padx=5)
        
        def update_q_label(val):
            self.q_label.config(text=f"{int(float(val))}")
            
        self.q_scale = ttk.Scale(q_inner, from_=1, to=100, variable=self.quality_var, command=update_q_label)
        self.q_scale.pack(side="left", fill="x", expand=True)

        # Output
        out_frame = ttk.LabelFrame(left, text="Output Folder")
        out_frame.pack(fill="x", pady=5)
        
        ttk.Label(out_frame, textvariable=self.output_dir, relief="sunken").pack(fill="x", pady=2)
        ttk.Button(out_frame, text="Select Output Folder...", command=self.select_output).pack(fill="x")

        # Rename Options
        rename_frame = ttk.LabelFrame(left, text="Rename Options")
        rename_frame.pack(fill="x", pady=5)
        
        ttk.Radiobutton(rename_frame, text="Keep Original Names", variable=self.rename_mode, value="none").pack(anchor="w")
        ttk.Radiobutton(rename_frame, text="Add Prefix", variable=self.rename_mode, value="prefix").pack(anchor="w")
        ttk.Radiobutton(rename_frame, text="Sequential Number Only", variable=self.rename_mode, value="sequential").pack(anchor="w")
        ttk.Radiobutton(rename_frame, text="Custom Pattern", variable=self.rename_mode, value="pattern").pack(anchor="w")
        
        # Prefix input
        prefix_frame = ttk.Frame(rename_frame)
        prefix_frame.pack(fill="x", padx=20, pady=(2, 5))
        ttk.Label(prefix_frame, text="Prefix:").pack(side="left")
        ttk.Entry(prefix_frame, textvariable=self.filename_prefix, width=15).pack(side="left", padx=5, fill="x", expand=True)
        ToolTip(ttk.Label(prefix_frame, text="(e.g., 'processed_')"), "Custom prefix for filenames")

        # Pattern input
        pat_frame = ttk.Frame(rename_frame)
        pat_frame.pack(fill="x", padx=20, pady=(2, 5))
        ttk.Label(pat_frame, text="Pattern:").pack(side="left")
        ttk.Entry(pat_frame, textvariable=self.filename_pattern, width=15).pack(side="left", padx=5, fill="x", expand=True)
        ToolTip(ttk.Label(pat_frame, text="(Use {original}, {n}, {width}, {height})"), "Pattern: {n}_{original}_{width}x{height}")


        # Resize
        rs = ttk.LabelFrame(left, text="Resize")
        rs.pack(fill="x", pady=5)
        
        self.resize_mode = tk.StringVar(value="none")
        ttk.Radiobutton(rs, text="Original", variable=self.resize_mode, value="none", command=self.toggle_resize).pack(anchor="w")
        
        # Dimensions
        dim_frame = ttk.Frame(rs)
        dim_frame.pack(fill="x", padx=20)
        ttk.Radiobutton(dim_frame, text="Dimensions", variable=self.resize_mode, value="dims", command=self.toggle_resize).pack(anchor="w")
        
        self.width_var = tk.StringVar()
        self.height_var = tk.StringVar()
        d_input = ttk.Frame(dim_frame)
        d_input.pack(fill="x", padx=20)
        ttk.Label(d_input, text="W:").pack(side="left")
        ttk.Entry(d_input, textvariable=self.width_var, width=5).pack(side="left", padx=2)
        ttk.Label(d_input, text="H:").pack(side="left")
        ttk.Entry(d_input, textvariable=self.height_var, width=5).pack(side="left", padx=2)

        # Percentage
        pct_frame = ttk.Frame(rs)
        pct_frame.pack(fill="x", padx=20)
        ttk.Radiobutton(pct_frame, text="Scale %", variable=self.resize_mode, value="scale", command=self.toggle_resize).pack(anchor="w")
        self.scale_var = tk.StringVar(value="50")
        ttk.Entry(pct_frame, textvariable=self.scale_var, width=5).pack(anchor="w", padx=20)

        # Watermark
        wm = ttk.LabelFrame(left, text="Watermark")
        wm.pack(fill="x", pady=5)
        
        self.wm_type = tk.StringVar(value="none")
        ttk.Radiobutton(wm, text="None", variable=self.wm_type, value="none", command=self.toggle_watermark).pack(anchor="w")
        
        # Image WM
        img_fr = ttk.Frame(wm)
        img_fr.pack(fill="x", padx=20)
        ttk.Radiobutton(img_fr, text="Image", variable=self.wm_type, value="image", command=self.toggle_watermark).pack(anchor="w")
        ttk.Button(img_fr, text="Select File...", command=self.select_watermark).pack(padx=20, fill="x")
        self.wm_path_label = ttk.Label(img_fr, text="No file selected", font=("small", 8))
        self.wm_path_label.pack(padx=20, anchor="w")

        # Text WM
        txt_fr = ttk.Frame(wm)
        txt_fr.pack(fill="x", padx=20)
        ttk.Radiobutton(txt_fr, text="Text", variable=self.wm_type, value="text", command=self.refresh_preview).pack(anchor="w")
        self.wm_text_var = tk.StringVar(value="Copyright")
        self.wm_text_var.trace_add("write", self.refresh_preview)
        ttk.Entry(txt_fr, textvariable=self.wm_text_var).pack(padx=20, fill="x")
        
        # Font Options
        font_fr = ttk.Frame(wm)
        font_fr.pack(fill="x", padx=20, pady=2)
        
        self.font_label = ttk.Label(font_fr, text="Font: Default", font=("small", 8))
        self.font_label.pack(anchor="w")
        
        f_btn_fr = ttk.Frame(font_fr)
        f_btn_fr.pack(fill="x", pady=2)
        
        ttk.Button(f_btn_fr, text="Select Font...", width=15, command=self.select_font).pack(side="left")
        
        ttk.Label(f_btn_fr, text="Size:").pack(side="left", padx=(10, 2))
        self.wm_font_size.trace_add("write", self.refresh_preview)
        ttk.Entry(f_btn_fr, textvariable=self.wm_font_size, width=5).pack(side="left")

        # Color Option
        c_btn_fr = ttk.Frame(font_fr)
        c_btn_fr.pack(fill="x", pady=2)
        ttk.Button(c_btn_fr, text="Color...", width=10, command=self.select_color).pack(side="left")
        self.color_preview = ttk.Label(c_btn_fr, text="   ", background=self.wm_color.get(), relief="solid", borderwidth=1)
        self.color_preview.pack(side="left", padx=5)


        
        # Common WM Ops
        op_fr = ttk.Frame(wm)
        op_fr.pack(fill="x", padx=20, pady=5)
        ttk.Label(op_fr, text="Opacity:").pack(side="left")
        self.wm_opacity = tk.BooleanVar(value=True)
        self.opacity_scale = ttk.Scale(op_fr, from_=0, to=255, orient="horizontal", command=self.refresh_preview)
        self.opacity_scale.set(128)
        self.opacity_scale.pack(side="left", fill="x", expand=True)

        # Options
        self.parallel = tk.BooleanVar(value=True)
        self.dry_run = tk.BooleanVar(value=False)

        ttk.Checkbutton(left, text="Parallel Processing", variable=self.parallel).pack(anchor="w")
        ttk.Checkbutton(left, text="Dry Run (no files written)", variable=self.dry_run).pack(anchor="w")
        ttk.Checkbutton(left, text="Remove EXIF Data", variable=self.remove_exif, command=self.toggle_resize).pack(anchor="w")


        # Actions
        ttk.Button(left, text="Run Batch", command=self.run_batch).pack(fill="x", pady=10)
        ttk.Button(left, text="Undo Last Run", command=self.undo_last).pack(fill="x", pady=2)
        ttk.Button(left, text="Reset Session", command=self.reset_session).pack(fill="x", pady=(0, 10))
        
        # Background Removal
        if HAS_BG_REMOVAL:
            ttk.Button(left, text="Background Removal", command=self.open_bg_removal_window).pack(fill="x", pady=2)


        # Progress
        self.progress = ttk.Progressbar(left, mode="determinate")
        self.progress.pack(fill="x", pady=10)

        # RIGHT PANEL - Preview and Console
        right = ttk.Frame(main)
        right.pack(side="right", fill="both", expand=True, padx=(10, 0))

        # Preview pane
        preview_frame = ttk.LabelFrame(right, text="Live Preview")
        preview_frame.pack(fill="both", expand=False, padx=5, pady=(5, 15))
        
        self.preview_label = ttk.Label(preview_frame, text="No preview")
        self.preview_label.pack(pady=15)

        btn_frame = ttk.Frame(preview_frame)
        btn_frame.pack(anchor="e", padx=5, pady=5)
        ttk.Button(btn_frame, text="View EXIF", command=self.view_exif).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="Dependencies & Licenses", command=self.view_dependencies).pack(side="left", padx=2)

        # Console pane
        console_frame = ttk.LabelFrame(right, text="Console Output")
        console_frame.pack(fill="both", expand=True, padx=5, pady=5)

        self.console = scrolledtext.ScrolledText(console_frame, height=10, wrap="word", state="disabled")
        self.console.pack(fill="both", expand=True, padx=5, pady=5)

        btn_frame = ttk.Frame(console_frame)
        btn_frame.pack(fill="x", padx=5, pady=(0, 5))
        ttk.Button(btn_frame, text="Clear Console", command=self.clear_console).pack(side="left", padx=2)

    def _setup_logging(self):
        logger = logging.getLogger()
        logger.setLevel(logging.DEBUG)
        
        # Remove existing handlers
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
        
        # Add text widget handler
        handler = TextWidgetHandler(self.console)
        handler.setFormatter(logging.Formatter('[%(levelname)s] %(message)s'))
        logger.addHandler(handler)
        
        # Also log to console for debugging
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter('[%(levelname)s] %(message)s'))
        logger.addHandler(console_handler)

    # ---------------- Data ---------------- #

    def _load_profiles(self):
        try:
            with open("profiles.json", "r") as f:
                self.profiles = json.load(f)
            self.profile_box["values"] = list(self.profiles.keys())
        except (FileNotFoundError, json.JSONDecodeError):
            self.profiles = {}

    # ---------------- Events ---------------- #

    def open_files(self):
        """Open file dialog to select image files"""
        paths = filedialog.askopenfilenames(
            filetypes=[("All Images", f"*{' *'.join(SUPPORTED_EXT)}"), ("All Files", "*.*")]
        )
        if paths:
            self._load_images(list(paths))

    def open_folder(self):
        """Open folder dialog to select a directory"""
        path = filedialog.askdirectory()
        if path:
            self._load_images([path])

    def _load_images(self, paths):
        """Load images from paths (can be files or folders)"""
        self.files.clear()
        for path in paths:
            if os.path.isdir(path):
                for root, _, files in os.walk(path):
                    for f in files:
                        if f.lower().endswith(SUPPORTED_EXT):
                            self.files.append(os.path.join(root, f))
            elif path.lower().endswith(SUPPORTED_EXT):
                self.files.append(path)

        self.drop.config(text=f"{len(self.files)} files loaded")
        logging.info(f"Loaded {len(self.files)} images")
        self.status_var.set(f"Loaded {len(self.files)} image(s)")

        if self.files:
            # Auto-set output folder to source folder if not already manually set
            if self.auto_output_dir:
                source_dir = os.path.dirname(self.files[0])
                self.output_dir.set(source_dir)
                logging.info(f"Auto-set output folder: {source_dir}")
            
            self.update_preview(self.files[0])
            self.update_info(self.files[0])

    def on_drop(self, event):
        paths = self.tk.splitlist(event.data)
        self._load_images(paths)

    def update_info(self, path):
        try:
            img = Image.open(path)
            self.info_var.set(f"Format: {img.format} | Size: {img.size[0]}x{img.size[1]}")
        except Exception:
            self.info_var.set("Could not read image info")

    def set_quick_format(self, fmt):
        self.options["format"] = fmt.lower()
        self.options["dry_run"] = False
        if fmt == "JPG":
             self.options["format"] = "jpeg"
             
        self.format_var.set(f"Target: {fmt}")
        self.profile_var.set("")

    def load_profile(self):
        name = self.profile_var.get()
        if not name:
            return

        self.options = self.profiles.get(name, {}).copy()
        logging.info(f"Profile loaded: {name}")
        messagebox.showinfo("Profile Loaded", name)
        
        # Reset quick format display
        if "format" in self.options:
            fmt = self.options["format"].upper()
            self.format_var.set(f"Target: {fmt}")

        if self.files:
            self.update_preview(self.files[0])
            self.update_info(self.files[0])

    def save_profile(self):
        """Save current options as a new profile"""
        dialog = tk.Toplevel(self)
        dialog.title("Save Profile")
        dialog.geometry("300x120")
        dialog.transient(self)
        dialog.grab_set()

        ttk.Label(dialog, text="Profile Name:").pack(padx=10, pady=10)
        name_var = tk.StringVar()
        entry = ttk.Entry(dialog, textvariable=name_var)
        entry.pack(padx=10, fill="x")
        entry.focus()

        def save():
            name = name_var.get().strip()
            if not name:
                messagebox.showerror("Error", "Profile name cannot be empty")
                return
            
            # Gather current settings
            opts = self.gather_options()
            self.profiles[name] = opts
            
            # Save to profiles.json
            try:
                with open("profiles.json", "w") as f:
                    json.dump(self.profiles, f, indent=2)
                self.profile_box["values"] = list(self.profiles.keys())
                logging.info(f"Profile saved: {name}")
                messagebox.showinfo("Success", f"Profile '{name}' saved")
                dialog.destroy()
            except Exception as e:
                logging.error(f"Failed to save profile: {e}")
                messagebox.showerror("Error", f"Failed to save profile: {e}")

        ttk.Button(dialog, text="Save", command=save).pack(pady=10)

    def clear_console(self):
        """Clear console output"""
        self.console.config(state="normal")
        self.console.delete("1.0", "end")
        self.console.config(state="disabled")

    def open_github(self):
        """Open project GitHub page in default browser"""
        import webbrowser
        webbrowser.open("https://github.com/leverlandlink/pyimg2img-engine")

    def select_watermark(self):
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg")])
        if path:
            self.options["watermark_source"] = path
            self.wm_path_label.config(text=os.path.basename(path))
            self.wm_type.set("image")
            self.update_ui_state()

    def select_output(self):
        path = filedialog.askdirectory()
        if path:
            self.output_dir.set(path)
            self.auto_output_dir = False  # Mark that user manually set output

    def reset_session(self):
        """Reset all session data and UI to defaults"""
        if messagebox.askyesno("Reset Session", "Clear all files, options, and console? This cannot be undone."):
            # Clear files and undo stack
            self.files.clear()
            self.undo_stack.clear()
            
            # Reset UI controls
            self.output_dir.set("")
            self.auto_output_dir = True
            self.drop.config(text="Drag images or folders here")
            self.preview_label.config(image="")
            self.preview_img = None
            self.info_var.set("No file loaded")
            self.status_var.set("Ready")
            self.format_var.set("Format: Default")
            self.progress["value"] = 0
            
            # Reset options
            self.options.clear()
            self.rename_mode.set("none")
            self.filename_prefix.set("")
            
            # Clear console
            self.clear_console()
            logging.info("Session reset")

    def toggle_resize(self):
        # Update options based on UI state
        pass # Options gathered at run-time usually, but for preview we might need immediate update
             # For simpler logic, let's gather options inside update_preview call or separate gather method
        if self.files:
            self.update_preview(self.files[0])

    def toggle_watermark(self):
        if self.files:
            self.update_preview(self.files[0])
            
    def select_font(self):
        path = filedialog.askopenfilename(filetypes=[("Font Files", "*.ttf *.otf"), ("All Files", "*.*")])
        if path:
            self.wm_font_path.set(path)
            self.font_label.config(text=f"Font: {os.path.basename(path)}")
            self.update_preview(self.files[0] if self.files else None)

    def select_color(self):
        color = colorchooser.askcolor(title="Choose Watermark Color", color=self.wm_color.get())
        if color[1]:
            self.wm_color.set(color[1])
            self.color_preview.config(background=color[1])
            self.update_preview(self.files[0] if self.files else None)

    def refresh_preview(self, *args):
        """Helper to trigger preview update from traces/commands"""
        if self.files:
            self.update_preview(self.files[0])

    def update_ui_state(self):
        # Could enable/disable entries based on radio selection
        if self.files:
            self.update_preview(self.files[0])

    def gather_options(self):
        # Base options
        opts = self.options.copy()
        
        # Resize
        rmode = self.resize_mode.get()
        if rmode == "dims":
            try:
                w = int(self.width_var.get())
                h = int(self.height_var.get())
                opts["resize"] = (w, h)
                if "scale" in opts: del opts["scale"]
            except ValueError:
                pass
        elif rmode == "scale":
            try:
                s = float(self.scale_var.get()) / 100.0
                opts["scale"] = s
                if "resize" in opts: del opts["resize"]
            except ValueError:
                pass
        else:
            if "resize" in opts: del opts["resize"]
            if "scale" in opts: del opts["scale"]

        # Watermark
        wmode = self.wm_type.get()
        opts["watermark_type"] = wmode
        if wmode == "image":
            # path is already in options['watermark_source'] if set via button
            # ensure we don't prefer text
            pass 
        if str(self.wm_type.get()) == "text":
            opts["watermark_source"] = self.wm_text_var.get()
            opts["watermark_font"] = self.wm_font_path.get()
            opts["watermark_color"] = self.wm_color.get()
            try:
                opts["watermark_font_size"] = int(self.wm_font_size.get())
            except ValueError:
                pass # Use default calculation
        else:
            if "watermark_source" in opts: del opts["watermark_source"]
        
        opts["strip_metadata"] = self.remove_exif.get()

        opts["watermark_opacity"] = self.opacity_scale.get()
        
        # Rename options
        opts["rename_mode"] = self.rename_mode.get()
        opts["filename_prefix"] = self.filename_prefix.get()
        opts["filename_pattern"] = self.filename_pattern.get()
        
        # Quality
        opts["quality"] = self.quality_var.get()
        
        return opts

    # ---------------- Preview ---------------- #

    def update_preview(self, path):
        try:
            # Gather current UI state into temp options
            current_opts = self.gather_options()
            
            img = process_preview(path, current_opts)
            img.thumbnail((400, 400))
            self.preview_img = ImageTk.PhotoImage(img)
            self.preview_label.config(image=self.preview_img)
        except Exception as e:
            # Don't show error box on every keystroke/update, maybe log?
            print(f"Preview Error: {e}") 
            # messagebox.showerror("Preview Error", str(e))

    # ---------------- Batch ---------------- #

    def run_batch(self):
        if not self.files:
            messagebox.showerror("No Files", "Add images first")
            return

        output = self.output_dir.get()
        if not output:
            output = filedialog.askdirectory()
            if not output:
                return
            
        opts = self.gather_options()
        opts["dry_run"] = self.dry_run.get()
        # Ensure format is set from quick convert or profile
        if "format" not in opts and "format" in self.options:
             opts["format"] = self.options["format"]

        self.progress["value"] = 0
        self.progress["maximum"] = len(self.files)
        self.status_var.set("Processing...")

        def progress_cb(current, total):
            self.after(0, lambda: self.progress.configure(value=current))
            self.after(0, lambda c=current, t=total: self.status_var.set(f"Processing {c}/{t}..."))
            self.after(0, self.update_idletasks)

        def task():
            try:
                logging.info(f"Starting batch processing: {len(self.files)} files")
                logging.info(f"Output folder: {output}")
                logging.info(f"Format: {opts.get('format', 'default')}")
                
                results = run_batch(
                    self.files,
                    output,
                    opts,
                    parallel=self.parallel.get(),
                    progress_cb=progress_cb
                )

                if not self.dry_run.get():
                    self.undo_stack.extend(results)

                logging.info(f"Batch processing complete: {len(results)} files processed")
                self.after(0, lambda r=len(results): self.status_var.set(f"Complete: {r} file(s) processed"))
                self.after(0, lambda: messagebox.showinfo("Done", "Batch processing complete"))
            except Exception as e:
                logging.exception("Batch processing failed")
                self.after(0, lambda: self.status_var.set("Error during processing"))
                self.after(0, lambda err=str(e): messagebox.showerror("Batch Error", err))

        threading.Thread(target=task, daemon=True).start()

    # ---------------- Undo ---------------- #

    def undo_last(self):
        removed = 0
        while self.undo_stack:
            path = self.undo_stack.pop()
            if os.path.exists(path):
                os.remove(path)
                removed += 1

        self.status_var.set(f"Undone: {removed} file(s) removed")
        messagebox.showinfo("Undo", f"Removed {removed} files")

    # ---------------- EXIF ---------------- #

    def view_exif(self):
        if not self.files:
            return

        path = self.files[0]
        exif = read_exif(path)

        win = tk.Toplevel(self)
        win.title("EXIF Data")
        win.geometry("600x450")
        win.minsize(400, 300)

        # Text widget frame
        text_frame = ttk.Frame(win)
        text_frame.pack(fill="both", expand=True, padx=5, pady=5)

        text = tk.Text(text_frame, wrap="word")
        text.pack(fill="both", expand=True)

        if not exif:
             text.insert("end", "No EXIF Data Found\n")
        else:
            for k, v in exif.items():
                text.insert("end", f"{k}: {v}\n")
            
        def save_exif():
            f = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text File", "*.txt")])
            if f:
                with open(f, "w", encoding="utf-8") as file:
                    file.write(text.get("1.0", "end"))
                messagebox.showinfo("Saved", "EXIF data exported")

        # Button frame
        btn_frame = ttk.Frame(win)
        btn_frame.pack(fill="x", padx=5, pady=(0, 5))
        ttk.Button(btn_frame, text="Export to Text", command=save_exif).pack(side="left", padx=2)

    # ---------- Dependencies/Licenses Window ---------- #

    def view_dependencies(self):
        """Display a window with project dependencies and their licenses"""
        win = tk.Toplevel(self)
        win.title("Dependencies & Licenses")
        win.geometry("750x550")
        win.minsize(600, 400)

        # Create a frame for info text
        info_frame = ttk.Frame(win)
        info_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Create text widget with scrollbar
        text = scrolledtext.ScrolledText(info_frame, wrap="word", state="normal")
        text.pack(fill="both", expand=True)

        # Define tag styles
        text.tag_configure("header", font=("Arial", 14, "bold"), foreground="#0066cc")
        text.tag_configure("section", font=("Arial", 11, "bold"), foreground="#004499")
        text.tag_configure("key", font=("Courier", 10, "bold"), foreground="#333333")
        text.tag_configure("url", font=("Courier", 9), foreground="#0066cc", underline=True)
        text.tag_configure("license", font=("Courier", 9), foreground="#990000")

        # Dependencies data
        dependencies = [
            {
                "name": "Pillow (PIL)",
                "version": ">= 12.0.0",
                "purpose": "Image processing and manipulation",
                "license": "HPND (Historical Permission Notice and Disclaimer)",
                "url": "https://github.com/python-pillow/Pillow",
                "license_url": "https://opensource.org/licenses/HPND"
            },
            {
                "name": "tkinterdnd2",
                "version": ">= 0.4.3",
                "purpose": "Drag-and-drop support for GUI",
                "license": "PSF License (Python Software Foundation)",
                "url": "https://github.com/pmgagne/tkinterdnd2",
                "license_url": "https://opensource.org/licenses/Python-2.0"
            },
            {
                "name": "pillow-heif",
                "version": ">= 0.13.0",
                "purpose": "HEIC/HEIF image format support",
                "license": "Apache License 2.0",
                "url": "https://github.com/bigcat88/pillow_heif",
                "license_url": "https://opensource.org/licenses/Apache-2.0"
            },
            {
                "name": "requests",
                "version": ">= 2.31.0",
                "purpose": "HTTP library (for future features)",
                "license": "Apache License 2.0",
                "url": "https://github.com/psf/requests",
                "license_url": "https://opensource.org/licenses/Apache-2.0"
            }
        ]

        # Insert header
        text.insert("end", "Project Dependencies & Licenses\n", "header")
        text.insert("end", "pyImg2ImgConvert\n", "section")
        text.insert("end", "\nProject License: ", "key")
        text.insert("end", "MIT License", "license")
        text.insert("end", " (see LICENSE file)\n")
        text.insert("end", "For more details, see: ", "key")
        text.insert("end", "LICENSES_DEPENDENCIES.md\n\n")
        text.insert("end", "=" * 70 + "\n\n")

        # Insert each dependency
        for dep in dependencies:
            text.insert("end", f"{dep['name']}\n", "section")
            text.insert("end", f"Version: ", "key")
            text.insert("end", f"{dep['version']}\n")
            text.insert("end", f"Purpose: ", "key")
            text.insert("end", f"{dep['purpose']}\n")
            text.insert("end", f"License: ", "key")
            text.insert("end", f"{dep['license']}\n")
            text.insert("end", f"Repository: ", "key")
            text.insert("end", f"{dep['url']}\n")
            text.insert("end", f"License Details: ", "key")
            text.insert("end", f"{dep['license_url']}\n")
            text.insert("end", "\n")

        # Add compatibility section
        text.insert("end", "=" * 70 + "\n")
        text.insert("end", "Compatibility Notes\n", "section")
        text.insert("end", "\nAll dependencies are compatible with the MIT License:\n")
        text.insert("end", "• MIT, Apache 2.0, HPND, PSF, and BSD licenses are permissive\n")
        text.insert("end", "• No GPL or AGPL dependencies used\n")
        text.insert("end", "• Minimal licensing obligations for commercial use\n\n")
        text.insert("end", "For full compatibility details, see LICENSES_DEPENDENCIES.md\n")
        text.insert("end", "2026 By LeverLandLink, mylocat09 and socialandr\n")

        text.config(state="disabled")

        # Button frame
        btn_frame = ttk.Frame(win)
        btn_frame.pack(fill="x", padx=5, pady=(0, 5))

        def open_licenses_file():
            """Open LICENSES_DEPENDENCIES.md in default viewer"""
            if os.path.exists("LICENSES_DEPENDENCIES.md"):
                import subprocess
                import sys
                if sys.platform == "win32":
                    os.startfile("LICENSES_DEPENDENCIES.md")
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", "LICENSES_DEPENDENCIES.md"])
                else:
                    subprocess.Popen(["xdg-open", "LICENSES_DEPENDENCIES.md"])
            else:
                messagebox.showwarning("File Not Found", "LICENSES_DEPENDENCIES.md not found in project root")

        ttk.Button(btn_frame, text="Open Full License Document", command=open_licenses_file).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="Close", command=win.destroy).pack(side="left", padx=2)

    # ---------- Background Removal Window ---------- #

    def open_bg_removal_window(self):
        """Open a dedicated window for background removal"""
        win = tk.Toplevel(self)
        win.title("Background Removal")
        win.geometry("800x700")
        win.minsize(600, 500)

        # State variables
        current_image_path = [None]
        current_preview = [None]
        
        # Create main container frame
        main_container = ttk.Frame(win)
        main_container.pack(fill="both", expand=True)
        
        # Create canvas with scrollbar
        canvas = tk.Canvas(main_container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Mousewheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        
        # Frame for image selection
        select_frame = ttk.LabelFrame(scrollable_frame, text="Select Image")
        select_frame.pack(fill="x", padx=10, pady=10)
        
        image_label = ttk.Label(select_frame, text="No image selected", foreground="gray")
        image_label.pack(pady=10)
        
        def select_image():
            path = filedialog.askopenfilename(
                filetypes=[("All Images", f"*{' *'.join(SUPPORTED_EXT)}"), ("All Files", "*.*")],
                title="Select image for background removal"
            )
            if path:
                current_image_path[0] = path
                image_label.config(text=os.path.basename(path), foreground="black")
                update_preview()
        
        ttk.Button(select_frame, text="Select Image...", command=select_image).pack(pady=5)
        
        # Frame for model selection
        model_frame = ttk.LabelFrame(scrollable_frame, text="Model Selection")
        model_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Label(model_frame, text="Model:").pack(side="left", padx=5)
        model_var = tk.StringVar(value=get_available_models()[0] if get_available_models() else "u2net")
        model_dropdown = ttk.Combobox(model_frame, textvariable=model_var, values=get_available_models(), state="readonly", width=30)
        model_dropdown.pack(side="left", padx=5, fill="x", expand=True)
        
        ttk.Label(model_frame, text="Models: Download on first use, cached locally", font=("small", 8), foreground="gray").pack(anchor="w", padx=5, pady=(5, 0))
        
        # Frame for preview
        preview_frame = ttk.LabelFrame(scrollable_frame, text="Preview")
        preview_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        preview_label = ttk.Label(preview_frame, text="Preview will appear here", background="gray", foreground="white")
        preview_label.pack(fill="both", expand=True, padx=5, pady=5)
        
        def update_preview():
            """Update preview of the selected image"""
            if not current_image_path[0]:
                preview_label.config(text="No image selected")
                return
            
            try:
                img = Image.open(current_image_path[0])
                # Scale image to fit preview
                max_size = 300
                img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
                
                photo = ImageTk.PhotoImage(img)
                current_preview[0] = photo
                preview_label.config(image=photo, text="")
            except Exception as e:
                preview_label.config(text=f"Error loading preview: {str(e)}", foreground="red")
                logging.error(f"Preview error: {e}")
        
        # Status frame
        status_frame = ttk.LabelFrame(scrollable_frame, text="Status")
        status_frame.pack(fill="x", padx=10, pady=10)
        
        status_label = ttk.Label(status_frame, text="Ready", relief=tk.SUNKEN, padding=(5, 2))
        status_label.pack(fill="x")
        
        # Progress bar
        progress = ttk.Progressbar(status_frame, mode="indeterminate")
        progress.pack(fill="x", pady=(5, 10))
        
        # Buttons frame (stays at bottom)
        btn_frame = ttk.Frame(win)
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        def process_background_removal():
            """Process the selected image for background removal"""
            if not current_image_path[0]:
                messagebox.showwarning("No Image", "Please select an image first")
                return
            
            # Ask for output location
            output_path = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[("PNG Image", "*.png"), ("All Files", "*.*")],
                initialfile=os.path.splitext(os.path.basename(current_image_path[0]))[0] + "_no_bg.png"
            )
            
            if not output_path:
                return
            
            # Disable buttons during processing
            process_btn.config(state="disabled")
            select_image_btn.config(state="disabled")
            model_dropdown.config(state="disabled")
            
            status_label.config(text="Processing...")
            progress.start()
            
            def process_thread():
                try:
                    def progress_callback(msg):
                        self.after(0, lambda: status_label.config(text=msg))
                    
                    remove_background(
                        current_image_path[0],
                        output_path,
                        model_var.get(),
                        progress_callback
                    )
                    
                    self.after(0, lambda: messagebox.showinfo("Success", f"Background removed!\nSaved to:\n{output_path}"))
                    self.after(0, lambda: status_label.config(text="Complete!"))
                    
                except Exception as e:
                    self.after(0, lambda: messagebox.showerror("Error", f"Failed to remove background:\n{str(e)}"))
                    self.after(0, lambda: status_label.config(text="Error"))
                    logging.error(f"Background removal error: {e}")
                
                finally:
                    progress.stop()
                    self.after(0, lambda: process_btn.config(state="normal"))
                    self.after(0, lambda: select_image_btn.config(state="normal"))
                    self.after(0, lambda: model_dropdown.config(state="readonly"))
            
            thread = threading.Thread(target=process_thread, daemon=True)
            thread.start()
        
        select_image_btn = ttk.Button(btn_frame, text="Select Image...", command=select_image)
        select_image_btn.pack(side="left", padx=2)
        
        process_btn = ttk.Button(btn_frame, text="Remove Background & Save", command=process_background_removal)
        process_btn.pack(side="left", padx=2)
        
        ttk.Button(btn_frame, text="Close", command=win.destroy).pack(side="left", padx=2)


if __name__ == "__main__":
    ImageTool().mainloop()
