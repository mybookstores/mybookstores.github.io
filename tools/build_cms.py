#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Decap CMS 构建脚本(在 GitHub 仓库根运行,即根目录就是站点根):
读取 content/posts/*.md(YAML frontmatter + Markdown),渲染成主题文章页,
并重建首页文章分页流、全站搜索索引。由 .github/workflows/build.yml 在 CMS 提交后自动触发。
依赖: Markdown, PyYAML(见 requirements.txt)
"""
import os, re, glob, json, html, shutil
from datetime import datetime
import markdown
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_DIR = os.path.join(ROOT, 'content', 'posts')
TEMPLATE = os.path.join(ROOT, '2024', '12', '24', 'hello-world', 'index.html')
PER_PAGE = 10
COVERS = [
    '/images/bg/006w2zMBly8hnatk2xn2lj30j60as0u5.jpg',
    '/images/bg/006w2zMBly8hnatjfg1grj30yr0jj455.jpg',
    '/images/bg/006w2zMBly8hncb90mqrdj30l60bwwgn.jpg',
    '/images/bg/006w2zMBly8hnatk3tj2sj30xc0ir47n.jpg',
    '/images/bg/006w2zMBly8hnatw8tac8j30n30czack.jpg',
    '/images/bg/006w2zMBly8hnatlzuc8vj30xc0irdk0.jpg',
]
SUFFIX = 'Russian Cat = Welcome to my blog! = ԅ(¯ㅂ¯ԅ)'


def esc(s):
    return html.escape(str(s), quote=False)


def slugify(text, used):
    s = re.sub(r'[<>"\']', '', text).strip()
    s = re.sub(r'\s+', '-', s) or 'section'
    out, n = s, 2
    while out in used:
        out, n = s + '-' + str(n), n + 1
    used.add(out)
    return out


def render_markdown(md_text):
    """Markdown → 主题 .body.md HTML,标题加 id/anchor,返回 (html, [(level,id,text)])"""
    raw = markdown.markdown(md_text, extensions=['fenced_code', 'tables', 'sane_lists'])
    used = set()
    heads = []

    def fix_head(m):
        tag, inner = m.group(1), m.group(2)
        lvl = int(tag[1])
        text = re.sub(r'<[^>]+>', '', inner).strip()
        hid = slugify(text, used)
        heads.append((lvl, hid, text))
        from urllib.parse import quote
        return f'<{tag} id="{hid}"><a class="anchor" href="#{quote(hid)}">#</a> {esc(text)}</{tag}>'

    raw = re.sub(r'<(h[1-6])[^>]*>(.*?)</\1>', fix_head, raw, flags=re.S)
    return raw, heads


def build_toc(heads):
    if not heads:
        return ''
    counters = [0] * 7
    items = []
    from urllib.parse import quote
    for lvl, hid, text in heads:
        counters[lvl] += 1
        for k in range(lvl + 1, 7):
            counters[k] = 0
        num = '.'.join(str(counters[k]) for k in range(2, lvl + 1)) + '.'
        items.append(
            f'<li class="toc-item toc-level-{lvl}">'
            f'<a class="toc-link" href="#{quote(hid)}">'
            f'<span class="toc-number">{num}</span> '
            f'<span class="toc-text">{esc(text)}</span></a></li>'
        )
    return '<ol class="toc">' + ''.join(items) + '</ol>'


def render_post(fm, body_md, tpl, out_dir, url):
    title = fm.get('title', '未命名')
    date = str(fm.get('date', ''))[:10]
    if not re.match(r'\d{4}-\d{2}-\d{2}', date):
        date = datetime.now().strftime('%Y-%m-%d')
    cats = fm.get('categories', []) or []
    if isinstance(cats, str):
        cats = [c.strip() for c in cats.split(',') if c.strip()]
    tags = fm.get('tags', []) or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(',') if t.strip()]
    summary = fm.get('summary', '') or ''
    cover = fm.get('cover', '') or COVERS[0]

    body_html, heads = render_markdown(body_md)
    toc_html = build_toc(heads)
    kw = '<meta name="keywords" content="' + esc(','.join(tags or cats)) + '">'
    cat_bread = ''
    if cats:
        from urllib.parse import quote
        cat_bread = ('<div class="breadcrumb"><a href="/categories/' + quote(cats[0]) + '/" '
                     'title="分类于 ' + esc(cats[0]) + '">' + esc(cats[0]) + '</a></div>')

    page = tpl
    page = re.sub(r'<title>.*?</title>', '<title>' + esc(title) + ' | ' + SUFFIX + '</title>', page, count=1)
    page = page.replace('<title>', kw + '<title>', 1)
    page = page.replace('<h1 itemprop="name headline">Hello World</h1>',
                        '<h1 itemprop="name headline">' + esc(title) + '</h1>', 1)
    page = re.sub(r'(<div class="body md" itemprop="articleBody">).*?(</div><footer>)',
                  lambda m: m.group(1) + body_html + m.group(2), page, count=1, flags=re.S)
    page = re.sub(r'(<div class="contents panel pjax" data-title="文章目录">).*?(</div>)',
                  lambda m: m.group(1) + toc_html + m.group(2), page, count=1, flags=re.S)
    page = page.replace('/2024/12/24/hello-world/', url)
    page = page.replace('2024-12-24', date)
    page = page.replace('2024-10-17', date)
    page = page.replace('title="Hello World"', 'title="' + esc(title) + '"')
    page = page.replace('>Hello World<', '>' + esc(title) + '<')
    if cat_bread and '<div class="breadcrumb"></div>' in page:
        page = page.replace('<div class="breadcrumb"></div>', cat_bread, 1)
    # 封面替换(首页卡片/上下篇背景)
    if cover and cover != COVERS[0]:
        page = re.sub(r'(data-background-image=")/images/bg/[^"]+"', lambda m: m.group(1) + cover + '"', page)

    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8').write(page)
    return dict(title=title, date=date, cats=cats, tags=tags, summary=summary, cover=cover, url=url)


def collect_all_posts():
    """扫描 20*/**/index.html 全部文章,按日期倒序返回 (date, title, url, summary, cover)"""
    posts = []
    for p in glob.glob(os.path.join(ROOT, '20*', '*', '*', '**', 'index.html'), recursive=True):
        s = open(p, encoding='utf-8').read()
        m_h1 = re.search(r'<h1 itemprop="name headline">(.*?)</h1>', s, re.S)
        if not m_h1:
            continue
        title = re.sub(r'<[^>]+>', '', m_h1.group(1)).strip()
        dt = re.search(r'<time[^>]*datetime="([^"]+)"', s)
        date = dt.group(1)[:10] if dt else ''
        if not date:
            continue
        url = '/' + os.path.relpath(p, ROOT).replace(os.sep, '/')
        ex = re.search(r'<div class="excerpt">(.*?)</div>', s, re.S)
        summary = html.unescape(re.sub(r'<[^>]+>', '', ex.group(1))).strip() if ex else ''
        cv = re.search(r'data-src="(/images/bg/[^"]+)"', s)
        cover = cv.group(1) if cv else COVERS[0]
        posts.append((date, title, url, summary, cover))
    return sorted(posts, key=lambda x: x[0], reverse=True)


def pagination(cur, total):
    parts = ['<nav class="pagination"><div class="inner">']
    if cur > 1:
        prev = '/' if cur == 2 else f'/page/{cur-1}/'
        parts.append('<a class="extend prev" rel="prev" href="' + prev + '"><i class="ic i-angle-left" aria-label="上一页"></i></a>')
    for p in range(1, total + 1):
        href = '/' if p == 1 else f'/page/{p}/'
        parts.append('<span class="page-number current">' + str(p) + '</span>' if p == cur
                     else '<a class="page-number" href="' + href + '">' + str(p) + '</a>')
    if cur < total:
        parts.append('<a class="extend next" rel="next" href="/page/' + str(cur+1) + '/"><i class="ic i-angle-right" aria-label="下一页"></i></a>')
    parts.append('</div></nav>')
    return ''.join(parts)


def card_html(post, idx):
    date, title, url, summary, cover = post
    cover = cover or COVERS[idx % len(COVERS)]
    return (
        '<article class="item"><div class="cover">'
        '<a href="' + url + '" itemprop="url" title="' + esc(title) + '">'
        '<img data-src="' + cover + '"></a></div>'
        '<div class="info"><div class="meta">'
        '<span class="item" title="创建时间：' + date + '"><span class="icon"><i class="ic i-calendar"></i> </span>'
        '<time itemprop="dateCreated datePublished" datetime="' + date + '">' + date + '</time> </span>'
        '</div><h3><a href="' + url + '" itemprop="url" title="' + esc(title) + '">' + esc(title) + '</a></h3>'
        '<div class="excerpt">' + esc(summary) + '</div>'
        '<a href="' + url + '" itemprop="url" title="' + esc(title) + '" class="btn">more...</a>'
        '</div></article>'
    )


def rebuild_home_pagination(posts):
    total = (len(posts) + PER_PAGE - 1) // PER_PAGE
    home = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    page_shell = open(os.path.join(ROOT, 'page', '2', 'index.html'), encoding='utf-8').read() \
        if os.path.exists(os.path.join(ROOT, 'page', '2', 'index.html')) else home

    def set_cards(shell, chunk, nav, is_home):
        i = shell.find('class="segments posts"')
        j = shell.find('<nav class="pagination"', i)
        assert i != -1 and j != -1
        seg_start = shell.rfind('<div', 0, i)
        after = shell.find('</nav>', j) + 6
        new_seg = '<div class="segments posts">' + ''.join(card_html(p, k) for k, p in enumerate(chunk)) + '</div></div>'
        return shell[:seg_start] + new_seg + nav + shell[after:]

    for p in range(1, total + 1):
        chunk = posts[(p - 1) * PER_PAGE : p * PER_PAGE]
        nav = pagination(p, total)
        out = set_cards(home if p == 1 else page_shell, chunk, nav, p == 1)
        path = os.path.join(ROOT, 'index.html') if p == 1 else os.path.join(ROOT, 'page', str(p), 'index.html')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w', encoding='utf-8').write(out)
    # 删除多余旧分页
    for name in os.listdir(os.path.join(ROOT, 'page')):
        if name.isdigit() and int(name) > total:
            shutil.rmtree(os.path.join(ROOT, 'page', name), ignore_errors=True)


def rebuild_search_index():
    items = []
    for p in glob.glob(os.path.join(ROOT, '20*', '*', '*', '**', 'index.html'), recursive=True):
        s = open(p, encoding='utf-8').read()
        m_h1 = re.search(r'<h1 itemprop="name headline">(.*?)</h1>', s, re.S)
        if not m_h1:
            continue
        title = re.sub(r'<[^>]+>', '', m_h1.group(1)).strip()
        kw = re.search(r'<meta name="keywords" content="([^"]*)"', s)
        cats = [x.strip() for x in kw.group(1).split(',') if x.strip()] if kw else []
        i = s.find('<div class="body md"')
        j = s.find('</div><footer>', i)
        body = re.sub(r'<[^>]+>', ' ', s[i:j]) if i != -1 and j != -1 else ''
        body = re.sub(r'\s+', ' ', body).strip()
        dt = re.search(r'<time[^>]*datetime="([^"]+)"', s)
        date = dt.group(1)[:10] if dt else ''
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        items.append(dict(title=title, path=rel, categories=cats, content=body[:4000], date=date))
    json.dump(items, open(os.path.join(ROOT, 'search-index.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))


def main():
    tpl = open(TEMPLATE, encoding='utf-8').read()
    n = 0
    for fp in sorted(glob.glob(os.path.join(POSTS_DIR, '*.md'))):
        raw = open(fp, encoding='utf-8').read()
        m = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)$', raw, re.S)
        if not m:
            continue
        fm = yaml.safe_load(m.group(1)) or {}
        body = m.group(2)
        date = str(fm.get('date', ''))[:10]
        if not re.match(r'\d{4}-\d{2}-\d{2}', date):
            date = datetime.now().strftime('%Y-%m-%d')
        slug = fm.get('slug') or os.path.splitext(os.path.basename(fp))[0]
        y, mo, d = date.split('-')
        url = f'/{y}/{mo}/{d}/{slug}/'
        render_post(fm, body, tpl, os.path.join(ROOT, y, mo, d, slug), url)
        n += 1
    posts = collect_all_posts()
    rebuild_home_pagination(posts)
    rebuild_search_index()
    print(f'CMS 构建完成:渲染 {n} 篇 Markdown,全站 {len(posts)} 篇文章,分页与搜索索引已同步')


if __name__ == '__main__':
    main()
