"""Data-only transfers through the production library and isolated files."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _speech_core.custom_labels import transfer
from _speech_core.custom_labels.store import LabelConflict, Library, canonical


def selector(identifier='target', app='tool|example tool'):
    return {'version': 1, 'app': app, 'backend': 'UIA', 'role': 'BUTTON',
            'id': identifier, 'class': 'Button',
            'container': {'id': 'dialog', 'class': 'Dialog', 'role': 'DIALOG'}}


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.library = Library(self.root / 'live')
        self.path = self.root / 'transfer.json'
        self.library.commit(selector(), 'Café', True)
        self.library.commit(selector(app='other|other tool'), 'Other', True)
        self.before = self.library.path.read_bytes()

    def export(self, app=None):
        transfer.Destination(self.path, self.library.path).write(transfer.export_data(self.library, app))

    def test_round_trip_scope_schema_and_runtime_identity(self):
        self.export('tool|example tool')
        data = json.loads(self.path.read_bytes())
        self.assertEqual(set(data), {'format', 'version', 'records'})
        self.assertEqual(data['version'], 1)
        self.assertEqual(data['records'], [{'label': 'Café', 'selector': selector()}])
        clone = Library(self.root / 'clone')
        records = transfer.read(self.path)
        self.assertFalse(clone.path.exists())
        clone.commit_batch(None, {}, records)
        clone = Library(clone.path.parent)
        self.assertFalse(clone.enabled)
        self.assertEqual(clone.lookup(selector()), 'Café')
        for different in (selector('TARGET'), selector(app='tool|different product')):
            self.assertEqual(clone.lookup(different), '')
        self.path.unlink()
        self.export()
        self.assertEqual(len(transfer.read(self.path)), 2)
        self.assertEqual(self.library.path.read_bytes(), self.before)

    def test_reject_whole_invalid_file(self):
        self.export()
        raw = self.path.read_bytes()
        for mutate in (
            lambda d: d.update(version=True), lambda d: d.update(version=2),
            lambda d: d.update(format='other'), lambda d: d.update(enabled=False),
            lambda d: d['records'].append(d['records'][0]),
            lambda d: d['records'][1].update(runtimeId=1),
            lambda d: d['records'][1].update(label='\ud800'),
            lambda d: d['records'][1].update(label='\x00'),
            lambda d: d['records'][1].update(label='    '),
            lambda d: d['records'][1].update(label='x' * 257),
            lambda d: d['records'][1]['selector'].update(id=42),
            lambda d: d['records'][1]['selector'].update(app='test|c:\\private'),
            lambda d: d['records'][1]['selector'].update(version=99),
            lambda d: d['records'][1]['selector'].update(hwnd=123),
            lambda d: d.update(records=[None] * 1001),
        ):
            with self.subTest(mutate=mutate):
                data = json.loads(raw)
                mutate(data)
                self.path.write_text(json.dumps(data), encoding='utf-8')
                with self.assertRaises(ValueError):
                    transfer.read(self.path)
        for data in (raw.replace(b'"label":', b'"label": "duplicate", "label":', 1),
                     b' ' * (1024 * 1024 + 1), b'[', b'\xff', b'[' * 1500):
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                transfer.read(self.path)
        self.assertEqual(self.library.path.read_bytes(), self.before)

    def test_existing_destination_and_live_alias_protection(self):
        self.path.write_bytes(b'existing')
        target = transfer.Destination(self.path, self.library.path)
        self.assertTrue(target.exists)
        data = transfer.export_data(self.library, None)
        with self.assertRaises(ValueError):
            target.write(data)
        self.assertEqual(self.path.read_bytes(), b'existing')
        target.write(data, overwrite=True)
        self.assertEqual(len(transfer.read(self.path)), 2)
        alias = self.root / 'alias.json'
        os.link(self.library.path, alias)
        probes = [alias, self.library.path, self.library.path.parent / '..' / 'live' / 'library.json']
        if os.name == 'nt':
            probes.extend([self.library.path.with_name('LIBRARY.JSON'), self.library.path.with_name('library.json:stream')])
        for path in probes:
            with self.subTest(path=path), self.assertRaises(ValueError):
                transfer.Destination(path, self.library.path)
        self.assertEqual(alias.read_bytes(), self.before)
        self.assertEqual(self.library.path.read_bytes(), self.before)

    def test_destination_races_and_atomic_export_failure(self):
        data = transfer.export_data(self.library, None)
        approved = transfer.Destination(self.path, self.library.path)
        self.path.write_bytes(b'appeared late')
        with self.assertRaises(ValueError):
            approved.write(data)
        approved = transfer.Destination(self.path, self.library.path)
        self.path.write_bytes(b'edited after confirmation')
        with self.assertRaises(ValueError):
            approved.write(data, overwrite=True)
        approved = transfer.Destination(self.path, self.library.path)
        with patch.object(os, 'replace', side_effect=OSError('denied')):
            with self.assertRaises(OSError):
                approved.write(data, overwrite=True)
        self.assertEqual(self.path.read_bytes(), b'edited after confirmation')
        self.assertEqual(set(self.root.iterdir()), {self.library.path.parent, self.path})

    @unittest.skipUnless(os.name == 'nt', 'Windows junction resolution')
    def test_live_library_is_protected_through_a_directory_junction(self):
        import _winapi
        alias = self.root / 'junction'
        _winapi.CreateJunction(str(self.library.path.parent), str(alias))
        self.addCleanup(alias.rmdir)
        with self.assertRaises(ValueError):
            transfer.Destination(alias / self.library.path.name, self.library.path)
        self.assertEqual(self.library.path.read_bytes(), self.before)

    def test_late_collision_aborts_enable_edits_and_imports(self):
        other = selector('new')
        record = {'selector': other, 'label': 'Imported'}
        self.library.commit(other, 'Quick editor', True)
        before = self.library.path.read_bytes()
        with self.assertRaises(LabelConflict):
            self.library.commit_batch(False, {canonical(selector()): ('Café', None)}, [record])
        self.assertEqual(self.library.path.read_bytes(), before)
        self.assertTrue(self.library.enabled)
        self.assertEqual(self.library.lookup(selector()), 'Café')
        self.assertEqual(self.library.lookup(other), 'Quick editor')

    def test_external_library_change_is_preserved_on_import_commit(self):
        other = selector('new')
        external = Library(self.library.path.parent)
        external.commit(other, 'External', True)
        before = external.path.read_bytes()
        with self.assertRaises(LabelConflict):
            self.library.commit_batch(False, {}, [{'selector': other, 'label': 'Imported'}])
        self.assertEqual(external.path.read_bytes(), before)
        self.assertTrue(self.library.enabled)
        self.assertEqual(self.library.lookup(other), '')


if __name__ == '__main__':
    unittest.main()
