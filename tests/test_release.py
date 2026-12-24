from pathlib import Path
import json
import unittest
import subprocess
import sys

class PackageTest(unittest.TestCase):
    def test_exit_codes(self):
        root=Path(__file__).resolve().parents[1]
        subprocess.run([sys.executable,'build.py'],cwd=root,check=True)
        for name,code,expected in [('pass',0,'PASS'),('constant',1,'FAIL'),('masked',1,'FAIL'),('gap',2,'PENDING'),('drift',2,'PENDING'),('missing',3,'INVALID')]:
            with self.subTest(name=name):
                p=subprocess.run([sys.executable,'dist/triggerproof-0.1.0.pyz','check',f'examples/{name}.json'],cwd=root,capture_output=True)
                self.assertEqual(p.returncode,code)
                self.assertEqual(json.loads(p.stdout)['status'],expected)
