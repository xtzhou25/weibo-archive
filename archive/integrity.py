"""Local media index. Never replace a recorded digest with a different one."""
import hashlib
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from .model import CST, media_items


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_manifest(root):
    path = Path(root) / 'manifest.json'
    if not path.exists():
        return {}
    doc = json.loads(path.read_text('utf-8'))
    if doc['schema_version'] != 1 or doc['algorithm'] != 'sha256' or not isinstance(doc['files'], dict):
        raise ValueError('无法识别现有媒体清单，已停止更新')
    return doc


def index_media(root, records, *, full=False, expected=None):
    from .export import atomic_text, safe_media
    root = Path(root)
    old = read_manifest(root)
    prior = old.get('files', {})
    expected = expected or {}
    references = defaultdict(list)
    lengths = defaultdict(set)
    for record in records:
        for item in media_items(record):
            if item['status'] != 'done':
                continue
            rel = item['path']
            references[rel].append([record.get('post_id', record['id']), record['id'], item['id']])
            if item.get('size_bytes') and not item.get('size_is_lower_bound'):
                lengths[rel].add(item['size_bytes'])
    # Keep references to previously catalogued files even when a record was edited.
    files, groups = {}, defaultdict(list)
    for rel in sorted(references.keys() | prior.keys() | expected.keys()):
        path = safe_media(root, rel)
        stat = path.stat()
        known = prior.get(rel, {})
        if not stat.st_size or lengths.get(rel, {stat.st_size}) != {stat.st_size}:
            raise OSError('媒体大小异常，保留原清单 ' + rel)
        stamp = str(stat.st_mtime_ns)
        cached = known.get('sha256')
        if not full and cached and known.get('mtime_ns') == stamp and known.get('bytes') == stat.st_size:
            sha = cached
        else:
            sha = digest(path)
            after = path.stat()
            if (after.st_size, after.st_mtime_ns) != (stat.st_size, stat.st_mtime_ns):
                raise OSError('文件在核验过程中发生变动 ' + rel)
        if (cached and cached != sha) or (rel in expected and expected[rel] != sha):
            raise OSError('媒体内容与原校验值不符，已停止更新 ' + rel)
        groups[sha].append(rel)
        files[rel] = {'sha256': sha, 'bytes': stat.st_size, 'mtime_ns': stamp,
                      'references': sorted(references.get(rel, []))}
    duplicates = {p: paths[0] for paths in groups.values() for p in paths[1:]}
    now = datetime.now(CST).isoformat(timespec='seconds')
    doc = {'schema_version': 1, 'algorithm': 'sha256', 'updated_at': now,
           'full_check_at': now if full else old.get('full_check_at'),
           'reference_fields': ['post_id', 'record_id', 'media_id'],
           'counts': {'files': len(files), 'references': sum(map(len, references.values())),
                      'bytes': sum(f['bytes'] for f in files.values()), 'distinct': len(groups),
                      'duplicate_groups': sum(len(paths) > 1 for paths in groups.values()),
                      'redundant_bytes': sum(files[p]['bytes'] for p in duplicates)},
           'duplicates': duplicates, 'files': files}
    atomic_text(root / 'manifest.json', json.dumps(doc, ensure_ascii=False, indent=2))
    return doc
