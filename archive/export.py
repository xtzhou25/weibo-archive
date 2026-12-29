import json
import os
from pathlib import Path

from .integrity import index_media, read_manifest

STATIC = Path(__file__).resolve().parent.parent / 'static'


def atomic_text(path, content):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(content, 'utf-8')
    os.replace(temporary, path)


def coverage_for(post, status):
    # A zero cursor confirms traversal, not the number of visible comments.
    status = dict(status or {'state': 'not_started', 'count': 0, 'coverage': 'incomplete',
                             'parent_links_unresolved': 0, 'errors': []})
    value = post.get('comments_reported')
    number = value if type(value) is int and value >= 0 else None
    delta = number - status['count'] if number is not None else None
    comparison = ('unknown' if delta is None else 'match' if delta == 0
                  else 'fewer_stored' if delta > 0 else 'more_stored')
    status.update(reported_count=number, reported_delta=delta, count_status=comparison)
    return status


def export_archive(store, uid, *, finalize=False, full=False):
    posts = store.posts()
    statuses = store.comment_statuses()
    for post in posts:
        post['comment_backup'] = coverage_for(post, statuses.get(post['id']))
    comments = store.all_comments()
    manifest = (index_media(store.root, posts + comments, full=full)
                if finalize else read_manifest(store.root))
    payload = {'schema_version': 2, 'account_uid': str(uid), 'posts': posts, 'comments': comments,
               'duplicate_media': manifest.get('duplicates', {})}
    raw = json.dumps(payload, ensure_ascii=False)
    atomic_text(store.root / 'archive.json', raw)
    safe = raw.replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    template = (STATIC / 'reader.html').read_text('utf-8')
    html = template.replace('/* READER_STYLE */', (STATIC / 'reader.css').read_text('utf-8'))
    html = html.replace('/* ARCHIVE_DATA */', 'const ARCHIVE = ' + safe + ';')
    html = html.replace('/* READER_SCRIPT */', (STATIC / 'reader.js').read_text('utf-8'))
    atomic_text(store.root / 'reader.html', html)
    if finalize:
        from .catalog import render_index
        from .reader_v2 import export_v2
        export_v2(store.root)
        history = store.root / 'history'
        history.mkdir(exist_ok=True)
        revisions = store.revision_index()
        atomic_text(history / 'changes.jsonl', ''.join(json.dumps(row, ensure_ascii=False) + '\n'
                                                     for row in revisions))
        issues = [{'post_id': p['id'], 'created_at': p['created_at'], **p['comment_backup']}
                  for p in posts if p['comment_backup']['count_status'] != 'match'
                  or p['comment_backup']['coverage'] != 'api_exhausted'
                  or p['comment_backup'].get('parent_links_unresolved')]
        atomic_text(store.root / 'comment-checks.json', json.dumps(issues, ensure_ascii=False, indent=2))
        render_index(store.root, payload, manifest, issues, revisions)


def safe_media(root, path):
    import re
    if not re.fullmatch(r'media/[a-f0-9]{32}\.(jpg|jpeg|png|gif|webp|avif|mp4|mov|webm|m4v)', path):
        raise ValueError('无效媒体路径')
    result = (Path(root) / path).resolve()
    if not result.is_relative_to((Path(root) / 'media').resolve()):
        raise ValueError('无效媒体路径')
    return result
