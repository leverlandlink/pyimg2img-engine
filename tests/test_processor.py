import unittest
import os
import shutil
from PIL import Image
from processor import strip_metadata, trim_image, apply_watermark

class TestProcessor(unittest.TestCase):

    def setUp(self):
        self.test_dir = "test_data"
        os.makedirs(self.test_dir, exist_ok=True)
        
        # Create a dummy image
        self.img_path = os.path.join(self.test_dir, "test.png")
        self.img = Image.new("RGB", (100, 100), color="red")
        self.img.save(self.img_path)

        # Create a dummy watermark
        self.wm_path = os.path.join(self.test_dir, "wm.png")
        self.wm = Image.new("RGBA", (50, 50), color=(0, 0, 255, 128))
        self.wm.save(self.wm_path)

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_strip_metadata(self):
        # Difficult to test effectively without a sample with deep exif, 
        # but we can ensure it returns a valid image and doesn't crash
        start_data = list(self.img.getdata())
        clean = strip_metadata(self.img)
        self.assertEqual(clean.size, self.img.size)
        self.assertEqual(list(clean.getdata()), start_data)

    def test_trim_image(self):
        # Create image with border
        img = Image.new("RGB", (100, 100), "white")
        # Center black box
        for x in range(25, 75):
            for y in range(25, 75):
                img.putpixel((x, y), (0, 0, 0))
        
        trimmed = trim_image(img)
        # Should be roughly 50x50
        self.assertEqual(trimmed.size, (50, 50))

    def test_apply_watermark_defaults(self):
        res = apply_watermark(self.img, self.wm_path)
        self.assertEqual(res.size, self.img.size)
        # Check a pixel where watermark should be (bottom right)
        # Base is red (255,0,0), WM is blue (0,0,255) semi-transparent
        # Result should be some mix
        p = res.getpixel((90, 90))
        self.assertNotEqual(p, (255, 0, 0))

    def test_apply_watermark_text(self):
        # Basic text watermark test
        res = apply_watermark(self.img, "Test", watermark_type="text", watermark_font_size=20, opacity=255)
        # Verify it's not same as original (pixels changed)
        # Text is white by default, img is red
        # Check center pixel
        p = res.getpixel((50, 50))
        # Center watermark position is default? No, default is bottom-right.
        # Let's use center to be sure we hit it or check bottom right
        res_center = apply_watermark(self.img, "Test", watermark_type="text", watermark_position="center", opacity=255)
        p_center = res_center.getpixel((50, 50))
        self.assertNotEqual(p_center, (255, 0, 0))

    def test_apply_watermark_position(self):
        res = apply_watermark(self.img, self.wm_path, watermark_position="top-left", watermark_padding=0)
        # Check top left pixel
        p = res.getpixel((0, 0))
        self.assertNotEqual(p, (255, 0, 0))

if __name__ == '__main__':
    unittest.main()
