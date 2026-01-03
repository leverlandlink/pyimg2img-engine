import unittest
from unittest.mock import patch, MagicMock
import cli
import sys

class TestCLI(unittest.TestCase):

    @patch('cli.run_batch')
    @patch('glob.glob')
    @patch('os.path.isfile')
    def test_args_mapping(self, mock_isfile, mock_glob, mock_run):
        # Setup mocks
        mock_glob.return_value = ["test.jpg"]
        mock_isfile.return_value = True
        
        # Simulate args
        test_args = [
            "cli.py", 
            "test.jpg", 
            "-o", "out_dir", 
            "--resize", "100", "100", 
            "--format", "webp",
            "--quality", "80",
            "--rename-mode", "pattern",
            "--pattern", "{n}_{original}"
        ]
        
        with patch.object(sys, 'argv', test_args):
            cli.main()
            
        # Verify run_batch was called
        self.assertTrue(mock_run.called)
        
        # Verify options mapping
        args, kwargs = mock_run.call_args
        files, output, options = args[0], args[1], args[2]
        
        self.assertEqual(output, "out_dir")
        self.assertEqual(options["resize"], (100, 100))
        self.assertEqual(options["format"], "webp")
        self.assertEqual(options["quality"], 80)
        self.assertEqual(options["rename_mode"], "pattern")
        self.assertEqual(options["filename_pattern"], "{n}_{original}")

if __name__ == '__main__':
    unittest.main()
