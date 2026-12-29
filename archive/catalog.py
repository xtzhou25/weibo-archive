"""Static local navigation. Never embeds comment bodies or contacts a remote site."""
from html import escape
from urllib.parse import quote

from .export import atomic_text

STYLE = """
*{box-sizing:border-box}body{background:#f6f5f0;color:#202f30;font:16px/1.65 "Microsoft YaHei",sans-serif;margin:0}
main{max-width:990px;margin:auto;padding:42px 24px}header{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
h1{font-size:30px;letter-spacing:.04em;margin:6px 0}h2{font-size:18px;margin:32px 0 12px}
a{color:#14665e;text-underline-offset:4px}a:hover{color:#9e4417}
small,p{color:#536361;font-size:14px;margin:6px 0}.primary{background:#145e55;color:white;display:inline-block;padding:11px 22px;text-decoration:none;border-radius:8px}
.primary:hover{background:#0e4d45;color:white}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:26px 0}
.stats div,details,section{background:white;border:1px solid #dce2dc;border-radius:10px;padding:14px 18px}
.stats strong{display:block;font:600 28px/1.5 'Segoe UI',sans-serif;font-variant-numeric:tabular-nums}
nav{display:flex;gap:10px 24px;flex-wrap:wrap;margin:12px 0}
details{margin:10px 0;overflow:auto}summary{cursor:pointer;font-weight:600}table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:9px 8px;text-align:left;border-bottom:1px solid #e1e5df}
td:first-child{white-space:nowrap}tr:last-child td{border:0}footer{margin-top:30px;border-top:1px solid #dce2dc;padding:12px 0}
@media(max-width:660px){main{padding:22px 14px}.stats{grid-template-columns:repeat(2,1fr)}details{padding:12px}td,th{padding:8px 4px}h1{font-size:24px}td:first-child{white-space:normal}}
"""


def page(title, body):
    return ('<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="referrer" content="no-referrer">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\';style-src \'unsafe-inline\'">'
            f'<title>{escape(title)}</title><style>{STYLE}</style><main>{body}</main></html>')


def link(path, label):
    return f'<a href="{escape(path)}">{escape(label)}</a>'


def render_index(root, payload, manifest, issues, revisions):
    counts = manifest['counts']
    days = sorted(p['created_at'][:10] for p in payload['posts'] if p.get('created_at'))
    period = f'{days[0]} 至 {days[-1]}' if days else '暂无发布日期'
    stats = [('微博', len(payload['posts'])), ('评论与回复', len(payload['comments'])),
             ('媒体文件', counts['files']), ('不同文件内容', counts['distinct'])]
    body = (f'<header><div><small>本地档案　/　{escape(period)}</small><h1>我的微博档案</h1></div>'
            '<a class="primary" href="reader-v2.html">打开九宫格阅读器 →</a></header>'
            '<div class="stats">' + ''.join(f'<div><small>{label}</small><strong>{n:,}</strong></div>'
                                          for label,n in stats) + '</div>')
    body += '<section><nav>' + link('reader.html','经典阅读器') + link('archive.json','结构化数据')
    body += ('</nav><p>主数据库为同目录的 archive.sqlite。两个阅读器共用 media 文件夹。'
             '阅读器内含私人正文，请勿直接公开分享。</p></section>')
    body += ('<h2>评论核查</h2><p>同一条微博可能出现在多组。计数来自不同时间，'
             '差额不代表一定丢失。点击日期可在九宫格阅读器中查看对应微博。</p>')
    groups = [('直接回复对象待确认',lambda i:i.get('parent_links_unresolved')),
              ('评论分页未完成',lambda i:i['coverage']!='api_exhausted'),
              ('本地条数低于平台记录',lambda i:i['count_status']=='fewer_stored'),
              ('本地条数高于平台记录',lambda i:i['count_status']=='more_stored'),
              ('无平台计数',lambda i:i['count_status']=='unknown')]
    labels = {'complete':'已遍历','error':'需重试','partial':'未完成','pending':'待继续','not_started':'未遍历'}
    for title, predicate in groups:
        selected = [i for i in issues if predicate(i)]
        body += f'<details><summary>{title}　{len(selected)} 条微博</summary>'
        if selected:
            body += '<table><tr><th>发布日期</th><th>平台曾显示</th><th>本地</th><th>分页</th><th>未明关系</th></tr>'
            for r in selected:
                url='reader-v2.html#post-'+quote(str(r['post_id']),safe='')
                date=link(url, (r.get('created_at') or '').replace('T',' ')[:16] or r['post_id'])
                value = r['reported_count'] if r['reported_count'] is not None else '未知'
                body += (f'<tr><td>{date}</td><td>{value}</td><td>{r["count"]}</td>'
                         f'<td>{labels.get(r["state"],"未知")}</td><td>{r.get("parent_links_unresolved",0)}</td></tr>')
            body += '</table>'
        body += '</details>'
    body += ('<h2>维护记录</h2><section>'
             f'<p>媒体占用 {counts["bytes"]/10**9:.2f} GB，共 {counts["references"]:,} 次引用。'
             f'{counts["duplicate_groups"]} 组内容重复，保留各自路径。'
             '同一条记录中的相同文件在阅读器中只展示一次。</p>'
             f'<p>最近全量哈希核验　{escape(str(manifest.get("full_check_at") or "尚未执行")[:19].replace("T"," "))}</p>'
             f'<nav>{link("manifest.json","媒体校验清单")}{link("comment-checks.json","评论差异明细")}'
             f'{link("history/changes.jsonl","修改记录索引")} </nav>'
             f'<p>主库已记录 {len(revisions):,} 次变更，历史内容保存在 revisions 表中。'
             '时间表示本机发现变更的时间。未观察到的历史编辑无法追溯。</p></section>')
    body += '<footer><small>仅供本机离线阅读　·　目录不会启动登录或抓取任务</small></footer>'
    atomic_text(root/'index.html',page('我的微博档案',body))
