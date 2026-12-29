"""Rebuild the offline catalog and readers from an existing local account."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

from archive.export import export_archive
from archive.store import Store


def refresh(account, *, full=False):
    account = Path(account).resolve()
    path = account / 'archive.sqlite'
    if not account.name.isdecimal() or not path.is_file() or path.is_symlink():
        raise ValueError('请指定已有的数字账号目录，目录内须有 archive.sqlite')
    # Reject unrelated or newer databases before Store runs any schema changes.
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if not {'posts', 'jobs', 'seen', 'totals'} <= tables or version > 2:
            raise ValueError('无法识别档案库或版本过新')
    export_archive(Store(account), account.name, finalize=True, full=full)
    return account / 'index.html'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='离线重建档案目录与两个阅读器，请先关闭备份程序。')
    parser.add_argument('--account-dir', required=True, type=Path, help='包含 archive.sqlite 的数字账号目录')
    parser.add_argument('--full', action='store_true', help='重新计算全部媒体的 SHA-256')
    args = parser.parse_args()
    try:
        print('已更新：', refresh(args.account_dir, full=args.full))
    except (ValueError, OSError, KeyError, sqlite3.Error) as exc:
        parser.exit(1, f'整理失败，请先检查原档案和媒体文件：{exc}\n')
