"""Check the release layout offline, with no browser, credentials or real archives."""
import hashlib
import json
from pathlib import Path
import posixpath
import re
import tempfile
import unittest
import zipfile

from tools.prepare_release import DOC_FILES, build


class DistributionTests(unittest.TestCase):
    def test_packaged_document_links_resolve_with_exact_case(self):
        root = Path(__file__).resolve().parents[1]
        files = set(DOC_FILES) | {'LICENSE'}
        for name in DOC_FILES:
            if not name.endswith('.md'):
                continue
            source = (root / name).read_text('utf-8')
            for link in re.findall(r'\]\(([^)]+)\)', source):
                target = link.split('#', 1)[0]
                if not target or '://' in target:
                    continue
                relative = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
                self.assertIn(relative, files, f'{name} -> {target}')

    def test_source_zip_includes_fresh_public_demo_and_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            result = build(Path(folder))
            with zipfile.ZipFile(result['zip']) as package:
                prefix = Path(result['directory']).name + '/'
                files = {name.removeprefix(prefix) for name in package.namelist()}
                manifest = json.loads(package.read(prefix + 'SOURCE_MANIFEST.json'))['files']
                self.assertEqual(files, set(manifest) | {'SOURCE_MANIFEST.json'})
                self.assertTrue(set(DOC_FILES) <= files)
                self.assertIn('tools/generate_demo.py', files)
                self.assertFalse(any(name.startswith('data/') or '.sqlite' in name for name in files))
                for name, digest in manifest.items():
                    self.assertEqual(hashlib.sha256(package.read(prefix + name)).hexdigest(), digest, name)
                demo = json.loads(package.read(prefix + 'demo/archive.json'))
                self.assertEqual(demo['account_uid'], 'demo')
                self.assertEqual({name for name in files if name.startswith('demo/')}, {
                    'demo/archive.json', 'demo/reader.html', 'demo/reader-v2.html',
                    *('demo/' + item['path'] for post in demo['posts'] for item in post['media']),
                })
