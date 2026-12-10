import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
PATH = 'statutes/title-18/chapter-47/section-1002.md'


class QualificationCLI(unittest.TestCase):
    def test_recipe_recheck_reuses_product_and_refuses_bad_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(['git', 'clone', '-q', str(ROOT), tmp], check=True)
            for name in ('qualify.py',):
                if (ROOT/name).exists():
                    shutil.copyfile(ROOT/name, repo/name)

            def run(path=PATH):
                return subprocess.run([sys.executable, 'qualify.py', path], cwd=repo,
                                      capture_output=True, text=True)

            def commit():
                subprocess.run(['git', 'add', 'qualify.py'], cwd=repo, check=True)
                subprocess.run(['git', '-c', 'user.name=Fixture', '-c', 'user.email=f@example.invalid',
                                'commit', '--allow-empty', '-qm', 'fixture recipe'], cwd=repo, check=True)

            self.assertTrue((repo/'qualify.py').exists(), 'qualification CLI missing')
            commit()
            first = json.loads(run().stdout)
            with (repo/'qualify.py').open('a') as f:
                f.write('\n# Recipe-only recheck fixture.\n')
            commit()
            second = json.loads(run().stdout)
            self.assertEqual(first['product'], second['product'])
            self.assertNotEqual(first['receipt'], second['receipt'])
            self.assertEqual(second, json.loads(run().stdout))
            self.assertNotEqual(run(PATH.replace('chapter-47', 'chapter-11')).returncode, 0)
            evidence = repo/'evidence/title-18/chapter-47/section-1002/later.md'
            evidence.write_text('different')
            self.assertNotEqual(run().returncode, 0)
            evidence.unlink()
            self.assertNotEqual(run().returncode, 0)
