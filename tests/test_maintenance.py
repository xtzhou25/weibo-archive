import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from archive.comments import normalize_comments
from archive.export import coverage_for, export_archive
from archive.integrity import index_media
from archive.model import normalize, options
from archive.store import Store
from refresh_local import refresh


class ArchiveMaintenanceTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.store = Store(self.root)
        self.config = options({})
        self.post = normalize({'id': 1, 'text': 'first'}, self.config)
        self.store.save_post(self.post)

    def comment(self, **more):
        raw = {'id': 10, 'text': 'complete', 'user': {'id': 2, 'screen_name': 'A'},
               'total_number': 0, **more}
        return normalize_comments([raw], '1', self.config)[0]

    def test_reference_does_not_erase_direct_fields(self):
        original = self.comment()
        self.store.save_comment(original)
        self.store.save_comment({**self.comment(text='preview', user={}, total_number=None),
                                 'referenced_only': True})
        self.assertEqual(self.store.all_comments(), [original])
        self.assertEqual(self.store.revision_index(), [])

    def test_direct_edit_and_explicit_relation_survive_partial_reference(self):
        record = self.comment(id=11, rootid=10, reply_id=10)
        self.store.save_comment(record)
        self.store.save_comment(self.comment(id=11, rootid=10, text='new', total_number=2))
        self.store.save_comment({**self.comment(id=11, rootid=10), 'referenced_only':True})
        result = self.store.all_comments()[0]
        self.assertEqual((result['parent_id'],result['text'],result['reply_count']),('10','new',2))
        self.assertEqual(len(self.store.revision_index()), 1)

    def test_revisions_preserve_old_text_and_ignore_poll_times(self):
        self.post['visibility']['checked_at']='later'
        self.store.save_post(self.post)
        self.assertFalse(self.store.revision_index())
        self.post['text']='second'
        self.store.save_post(self.post)
        self.store.save_post(self.post)
        self.assertEqual([x['fields'] for x in self.store.revision_index()], [['text']])
        with self.store.connection() as db:
            self.assertEqual(json.loads(db.execute('select previous from revisions').fetchone()[0])['text'],'first')

    def test_failed_write_rolls_back_revision(self):
        self.store.save_comment(self.comment())
        with self.assertRaises(ValueError):
            with self.store.connection() as db:
                self.store._write_comment(db,self.comment(text='changed'))
                raise ValueError('cancel')
        self.assertEqual(self.store.all_comments()[0]['text'],'complete')
        self.assertFalse(self.store.revision_index())

    def test_count_difference_independent_of_cursor(self):
        done={'count': 1, 'coverage':'api_exhausted', 'state':'complete'}
        for value,state in [(2,'fewer_stored'),(1,'match'),(0,'more_stored'),(None,'unknown')]:
            result=coverage_for({'comments_reported':value},done)
            self.assertEqual(result['count_status'], state)
            self.assertEqual(result['coverage'],'api_exhausted')

    def test_media_index_retains_paths_and_rejects_same_size_changes(self):
        (self.root/'media').mkdir()
        items=[]
        for char in 'ab':
            ident=char*32
            rel='media/'+ident+'.jpg'
            (self.root/rel).write_bytes(b'abc')
            items.append({'id':ident, 'path':rel,'kind':'image','status':'done'})
        post={**self.post, 'media':items}
        self.store.save_post(post)
        result=index_media(self.root,[post],full=True)
        self.assertEqual(result['counts']['distinct'],1)
        self.assertEqual(result['counts']['redundant_bytes'],3)
        self.assertEqual(len(result['files']),2)
        export_archive(self.store,'1',finalize=True)
        original=(self.root/'manifest.json').read_bytes()
        (self.root/rel).write_bytes(b'xyz')
        with self.assertRaises(OSError):
            index_media(self.root,[post],full=True)
        self.assertEqual(original,(self.root/'manifest.json').read_bytes())

    def test_offline_upgrade_from_database_without_revisions(self):
        account = self.root / '123'
        self.post['text'] = 'upgrade-private-content'
        old = Store(account)
        old.save_post(self.post)
        with old.connection() as db:
            db.execute('DROP TABLE revisions')
        index = refresh(account, full=True)
        self.assertTrue(index.is_file())
        self.assertNotIn(self.post['text'], index.read_text('utf-8'))
        self.assertTrue(json.loads((account / 'manifest.json').read_text('utf-8'))['full_check_at'])
        self.assertEqual(Store(account).posts(), [self.post])
        self.assertEqual(Store(account).revision_index(), [])

    def test_refresh_does_not_create_or_modify_unrelated_database(self):
        account = self.root / '456'
        with self.assertRaises(ValueError):
            refresh(account)
        self.assertFalse(account.exists())
        account.mkdir()
        path = account / 'archive.sqlite'
        path.touch()
        with self.assertRaises(ValueError):
            refresh(account)
        self.assertEqual(path.read_bytes(), b'')

    def test_history_index_excludes_private_bodies(self):
        self.post['text'] = 'old-private-body'
        self.store.save_post(self.post)
        self.post['text'] = 'updated-private-body'
        self.store.save_post(self.post)
        export_archive(self.store, '1', finalize=True)
        for name in ('history/changes.jsonl', 'index.html', 'comment-checks.json', 'manifest.json'):
            self.assertNotIn('private-body', (self.root / name).read_text('utf-8'))

    def test_reader_and_catalog_updated_together(self):
        self.post['comments_reported']=2
        self.store.save_post(self.post)
        self.store.save_comment(self.comment())
        export_archive(self.store,'1',finalize=True)
        self.assertIn('reader-v2.html#post-1',(self.root/'index.html').read_text('utf-8'))
        for file in ['reader.html','reader-v2.html']:
            html=(self.root/file).read_text('utf-8')
            payload,_=json.JSONDecoder().raw_decode(html.split('const ARCHIVE = ',1)[1])
            self.assertEqual(payload,json.loads((self.root/'archive.json').read_text('utf-8')))
            self.assertEqual(payload['posts'][0]['comment_backup']['reported_delta'],1)
