import unittest
import os
import shutil
from PIL import Image
from processor import ImagePipeline

class TestRenaming(unittest.TestCase):

    def setUp(self):
        self.test_dir = "test_data_rename"
        os.makedirs(self.test_dir, exist_ok=True)
        self.img_path = os.path.join(self.test_dir, "photo.jpg")
        self.img = Image.new("RGB", (100, 50), color="blue")
        self.img_path_abs = os.path.abspath(self.img_path)
        
    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_rename_original(self):
        opts = {"rename_mode": "none"}
        pipeline = ImagePipeline(opts)
        out = pipeline.get_output_path(self.img_path, self.test_dir, 1, self.img)
        self.assertEqual(os.path.basename(out), "001_photo.png") 

    def test_rename_pattern_simple(self):
        opts = {"rename_mode": "pattern", "filename_pattern": "{original}_v2"}
        pipeline = ImagePipeline(opts)
        out = pipeline.get_output_path(self.img_path, self.test_dir, 1, self.img)
        self.assertEqual(os.path.basename(out), "photo_v2.png")

    def test_rename_pattern_vars(self):
        opts = {"rename_mode": "pattern", "filename_pattern": "{n}_{width}x{height}"}
        pipeline = ImagePipeline(opts)
        out = pipeline.get_output_path(self.img_path, self.test_dir, 5, self.img)
        self.assertEqual(os.path.basename(out), "005_100x50.png")

if __name__ == '__main__':
    unittest.main()
