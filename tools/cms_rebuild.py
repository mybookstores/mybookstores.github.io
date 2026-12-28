#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
后台(CMS)全站重建器 —— 在 GitHub 仓库根运行,根目录即站点根。

唯一真相源:content/posts/*.md (YAML frontmatter + Markdown)。
后台的新建 / 编辑 / 删除都会先改动 md,再由 .github/workflows/build.yml 触发本脚本,
把整站同步到与 md 一致的状态。

设计原则(重要):
  1. 已有页面一律"以自身为模板"做字段级替换,不套用固定模板重渲染,
     避免把本地精修过的 post-nav / rpost / 卡片结构等内容冲掉。
  2. 新建页面才使用 tools/templates/*.html。
  3. 删除 md 后,对应的文章页 / 归档 / 分类 / 标签 / 分页会被物理清理。
  4. 所有索引(归档、分类、标签、订阅源、首页分页、搜索索引、侧栏计数、
     随机文章、上下篇导航)统一以 md 重建,保证彼此一致。
依赖:Markdown, PyYAML(见 requirements.txt)
"""
import os, re, glob, json, html, shutil
from datetime import datetime
from urllib.parse import quote, unquote
import markdown
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_DIR = os.path.join(ROOT, 'content', 'posts')
TPL_DIR = os.path.join(ROOT, 'tools', 'templates')
PER_PAGE = 10
SUFFIX = 'Russian Cat = Welcome to my blog! = ԅ(¯ㅂ¯ԅ)'
BASE = 'http://example.com'
COVERS = [
    '/images/bg/006w2zMBly8hnatk2xn2lj30j60as0u5.jpg',
    '/images/bg/006w2zMBly8hnatjfg1grj30yr0jj455.jpg',
    '/images/bg/006w2zMBly8hncb90mqrdj30l60bwwgn.jpg',
    '/images/bg/006w2zMBly8hnatk3tj2sj30xc0ir47n.jpg',
    '/images/bg/006w2zMBly8hnatw8tac8j30n30czack.jpg',
    '/images/bg/006w2zMBly8hnatlzuc8vj30xc0irdk0.jpg',
]
# 站点页面(排除后台/工具/内容源)
SKIP_TOP = {'admin', 'tools', 'content', '.github', '.git'}


def esc(s):
    return html.escape(str(s), quote=False)


def escq(s):
    return html.escape(str(s), quote=True)


def read(path):
    return open(path, encoding='utf-8').read()


def write(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(s)


def all_pages():
    out = []
    for p in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        rel = os.path.relpath(p, ROOT)
        if rel.split(os.sep)[0] in SKIP_TOP:
            continue
        out.append(p)
    return out


# ---------------------------------------------------------------- 读 md
def read_md_posts():
    """返回按日期倒序的文章元数据列表"""
    posts = []
    for fp in sorted(glob.glob(os.path.join(POSTS_DIR, '*.md'))):
        raw = read(fp)
        m = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)$', raw, re.S)
        if not m:
            continue
        fm = yaml.safe_load(m.group(1)) or {}
        body_md = m.group(2)
        date = str(fm.get('date', ''))[:10]
        if not re.match(r'\d{4}-\d{2}-\d{2}', date):
            date = datetime.now().strftime('%Y-%m-%d')
        cats = fm.get('categories', []) or []
        tags = fm.get('tags', []) or []
        if isinstance(cats, str):
            cats = [x.strip() for x in cats.split(',') if x.strip()]
        if isinstance(tags, str):
            tags = [x.strip() for x in tags.split(',') if x.strip()]
        slug = str(fm.get('slug') or os.path.splitext(os.path.basename(fp))[0])
        y, mo, d = date.split('-')
        posts.append(dict(
            name=os.path.basename(fp), title=str(fm.get('title') or '未命名'),
            date=date, cats=list(cats), tags=list(tags),
            summary=str(fm.get('summary') or ''),
            cover=str(fm.get('cover') or ''),
            slug=slug, url=f'/{y}/{mo}/{d}/{slug}/',
            body_md=body_md, cat=cats[0] if cats else '',
        ))
    return sorted(posts, key=lambda p: (p['date'], p['slug']), reverse=True)


# ------------------------------------------------------- Markdown 渲染
def slugify(text, used):
    s = re.sub(r'[<>"\']', '', text).strip()
    s = re.sub(r'\s+', '-', s) or 'section'
    out, n = s, 2
    while out in used:
        out, n = s + '-' + str(n), n + 1
    used.add(out)
    return out


def render_markdown(md_text):
    raw = markdown.markdown(md_text, extensions=['fenced_code', 'tables', 'sane_lists'])
    used, heads = set(), []

    def fix_head(m):
        tag, inner = m.group(1), m.group(2)
        lvl = int(tag[1])
        text = re.sub(r'<[^>]+>', '', inner).strip()
        hid = slugify(text, used)
        heads.append((lvl, hid, text))
        return f'<{tag} id="{hid}"><a class="anchor" href="#{quote(hid)}">#</a> {esc(text)}</{tag}>'

    raw = re.sub(r'<(h[1-6])[^>]*>(.*?)</\1>', fix_head, raw, flags=re.S)
    return raw, heads


def build_toc(heads):
    if not heads:
        return ''
    counters = [0] * 7
    items = []
    for lvl, hid, text in heads:
        counters[lvl] += 1
        for k in range(lvl + 1, 7):
            counters[k] = 0
        num = '.'.join(str(counters[k]) for k in range(2, lvl + 1)) + '.'
        items.append(f'<li class="toc-item toc-level-{lvl}"><a class="toc-link" href="#{quote(hid)}">'
                     f'<span class="toc-number">{num}</span> <span class="toc-text">{esc(text)}</span></a></li>')
    return '<ol class="toc">' + ''.join(items) + '</ol>'


def word_count(p):
    t = re.sub(r'```.*?```', '', p['body_md'], flags=re.S)
    t = re.sub(r'[#>*`\-\[\]()|]', '', t)
    return len(re.sub(r'\s+', '', t))


def _norm_html(s):
    """忽略标签间纯排版空白,用于判断正文是否需要重写"""
    return re.sub(r'>\s+<', '><', s).strip()


# ------------------------------------------------------------ 文章页渲染
def update_post_page(base, p):
    """以页面自身为模板,只替换内容字段,保留全部结构组件"""
    body_html, heads = render_markdown(p['body_md'])
    toc_html = build_toc(heads)

    # 旧标题(HTML 转义形态)→ 全局替换为新标题,同步 title 属性 / 链接文字
    m_old = re.search(r'<title>(.*?)</title>', base, re.S)
    old_title = ''
    if m_old:
        old_title = re.sub(r'\s*\|\s*' + re.escape(SUFFIX) + r'\s*$', '', m_old.group(1))
    if old_title and old_title != p['title'] and 'Hello World' not in old_title:
        base = base.replace(old_title, esc(p['title']))
    # 模板里的 Hello World 占位
    base = base.replace('Hello World', esc(p['title']))
    # 模板里的旧 URL / 日期占位
    base = base.replace('/2024/12/24/hello-world/', p['url'])
    base = base.replace('2024-12-24', p['date']).replace('2024-10-17', p['date'])

    base = re.sub(r'<title>.*?</title>',
                  '<title>' + esc(p['title']) + ' | ' + SUFFIX + '</title>', base, count=1)
    kw = ','.join(p['tags'] or p['cats'])
    if '<meta name="keywords"' in base:
        base = re.sub(r'<meta name="keywords" content="[^"]*">',
                      '<meta name="keywords" content="' + esc(kw) + '">', base, count=1)
    else:
        base = base.replace('<title>', '<meta name="keywords" content="' + esc(kw) + '"><title>', 1)
    # canonical
    base = re.sub(r'(<link rel="canonical" href=")[^"]+(")',
                  lambda m: m.group(1) + BASE + p['url'] + m.group(2), base, count=1)
    # PJAX 高亮用的 LOCAL.path,模板里遗留的是 2024/12/24/hello-world/
    base = re.sub(r'(var LOCAL=\{path:")[^"]*(")',
                  lambda m: m.group(1) + p['url'].lstrip('/') + m.group(2), base, count=1)
    # 正文(仅当 Markdown 渲染结果确实变化时才替换,避免无谓重写整站)
    body_m = re.search(r'(<div class="body md" itemprop="articleBody">)(.*?)(</div><footer>)', base, re.S)
    if body_m and _norm_html(body_m.group(2)) != _norm_html(body_html):
        base = base[:body_m.start(2)] + body_html + base[body_m.end(2):]
    # 目录
    base = re.sub(r'(<div class="contents panel pjax" data-title="文章目录">).*?(</div>)',
                  lambda m: m.group(1) + toc_html + m.group(2), base, count=1, flags=re.S)
    # 面包屑分类
    if p['cat']:
        cb = ('<div class="breadcrumb"><a href="/categories/' + quote(p['cat']) +
              '/" title="分类于 ' + esc(p['cat']) + '">' + esc(p['cat']) + '</a></div>')
        if '<div class="breadcrumb"></div>' in base:
            base = base.replace('<div class="breadcrumb"></div>', cb, 1)
    # 封面
    if p['cover']:
        base = re.sub(r'data-background-image="/images/bg/[^"]+"',
                      'data-background-image="' + p['cover'] + '"', base)
    return base


def render_posts(posts):
    tpl = read(os.path.join(TPL_DIR, 'post.html'))
    for p in posts:
        target = os.path.join(ROOT, p['url'].strip('/'), 'index.html')
        base = read(target) if os.path.exists(target) else tpl
        write(target, update_post_page(base, p))


# ------------------------------------------------------------ 孤儿清理
def prune_orphans(posts):
    valid_urls = {p['url'] for p in posts}
    valid_years = {p['date'][:4] for p in posts}
    valid_months = {p['date'][:4] + '/' + p['date'][5:7] for p in posts}
    valid_cats = {p['cat'] for p in posts if p['cat']}
    valid_tags = {t for p in posts for t in p['tags']}
    removed = []

    # 文章页
    for fp in glob.glob(os.path.join(ROOT, '20[0-9][0-9]', '*', '*', '*', 'index.html')):
        url = '/' + os.path.relpath(os.path.dirname(fp), ROOT).replace(os.sep, '/') + '/'
        if url not in valid_urls:
            shutil.rmtree(os.path.dirname(fp), ignore_errors=True)
            removed.append(url)
    # 分页
    total = max(1, (len(posts) + PER_PAGE - 1) // PER_PAGE)
    for d in glob.glob(os.path.join(ROOT, 'page', '*')):
        if os.path.isdir(d) and os.path.basename(d).isdigit() and int(os.path.basename(d)) > total:
            shutil.rmtree(d, ignore_errors=True)
            removed.append('page/' + os.path.basename(d))
    # 归档年 / 月
    for d in glob.glob(os.path.join(ROOT, 'archives', '20[0-9][0-9]')):
        y = os.path.basename(d)
        if y not in valid_years:
            shutil.rmtree(d, ignore_errors=True)
            removed.append('archives/' + y)
            continue
        for md in glob.glob(os.path.join(d, '[0-9][0-9]')):
            if y + '/' + os.path.basename(md) not in valid_months:
                shutil.rmtree(md, ignore_errors=True)
                removed.append('archives/' + y + '/' + os.path.basename(md))
    # 分类 / 标签
    for kind, valid in [('categories', valid_cats), ('tags', valid_tags)]:
        for d in glob.glob(os.path.join(ROOT, kind, '*')):
            if os.path.isdir(d) and unquote(os.path.basename(d)) not in valid:
                shutil.rmtree(d, ignore_errors=True)
                removed.append(kind + '/' + os.path.basename(d))
    # 清空的父目录
    for _ in range(3):
        for root, dirs, files in os.walk(ROOT, topdown=False):
            rel = os.path.relpath(root, ROOT)
            if rel == '.' or rel.split(os.sep)[0] in SKIP_TOP:
                continue
            if not os.listdir(root):
                os.rmdir(root)
    return removed


# ------------------------------------------------------------ 索引页外壳
def list_item(p, tag_page=False):
    """归档/分类/标签页的 <article class="item normal"> 条目,复刻原版结构"""
    d = p['date']
    if tag_page:
        meta = ('<div class="meta"><time itemprop="dateCreated" datetime="' + d +
                'T12:00:00+08:00" content="' + d + '">' + d + ' </time><span><a href="/categories/' +
                quote(p['cat']) + '/">' + esc(p['cat']) + '</a></span></div>')
    else:
        meta = ('<div class="meta"><time itemprop="dateCreated" datetime="' + d +
                'T12:00:00+08:00" content="' + d + '">' + d[5:] + '</time></div>')
    return ('<article class="item normal" itemscope itemtype="http://schema.org/Article">' + meta +
            '<div class="title"><a href="' + p['url'] + '" itemprop="url"><span itemprop="name">' +
            esc(p['title']) + '</span></a></div></article>')


def shell_of(tpl_name, fallback_path=None):
    p = os.path.join(TPL_DIR, tpl_name)
    if os.path.exists(p):
        return read(p)
    if fallback_path and os.path.exists(fallback_path):
        return read(fallback_path)
    return None


def replace_main(shell, inner):
    """把 #main 里的 .collapse.wrap 内容替换为 inner,保留前后外壳"""
    i = shell.find('<div id="main" class="pjax">')
    j = shell.find('<div id="sidebar"', i)
    if i == -1 or j == -1:
        return shell
    main = shell[i:j]
    k = main.find('<div class="collapse wrap">')
    if k == -1:
        return shell
    # .collapse.wrap 之后到 #main 闭合(结尾 '</div></div>')
    body_start = k + len('<div class="collapse wrap">')
    tail = '</div></div>'
    e = main.rfind(tail)
    if e != -1:
        new_main = main[:body_start] + inner + main[e:]
    else:
        # 模板(如年归档)尾部是 ...</article></div><nav ...>...</nav></div>,
        # 连续两个 </div> 的锚点不存在。此时只取最后一个 </div> 作为 #main 闭合,
        # 并补回 .collapse.wrap 的闭合;模板自带的分页导航不该带进新页面。
        e = main.rfind('</div>')
        new_main = main[:body_start] + inner + '</div>' + (main[e:] if e != -1 else '</div>')
    return shell[:i] + new_main + shell[j:]


def page_title(rel):
    """按页面路径生成 <title>;新建页若套模板会继承 2024 / Hexo 等旧标题"""
    a = rel.split('/') if rel else []
    if not a:
        return SUFFIX
    if a[0] == 'archives':
        if len(a) == 1:
            t = '归档'
        elif len(a) == 2:
            t = a[1] + ' 年 - 归档'
        else:
            t = a[1] + ' 年 / ' + a[2] + ' 月 - 归档'
    elif a[0] == 'categories':
        t = '全部分类' if len(a) == 1 else '分类：' + unquote(a[1])
    elif a[0] == 'tags':
        t = '全部标签' if len(a) == 1 else '标签：' + unquote(a[1])
    else:
        return None
    return t + ' | ' + SUFFIX


def write_index_page(rel, tpl_name, inner):
    path = os.path.join(ROOT, rel, 'index.html')
    # 页面已存在时以自身为外壳(保真度最高),只有新建页才用模板
    shell = read(path) if os.path.exists(path) else shell_of(tpl_name)
    if shell is None:
        return
    out = replace_main(shell, inner)
    # 顶层索引页 canonical / LOCAL.path 校正
    # 新建页若套用模板,会继承模板的 path:"archives/2024/...",导致 PJAX 高亮错乱
    relpath = rel + '/' if rel else ''
    canonical = BASE + '/' + relpath
    out = re.sub(r'(<link rel="canonical" href=")[^"]+(")',
                lambda m: m.group(1) + canonical + m.group(2), out, count=1)
    out = re.sub(r'(var LOCAL=\{path:")[^"]*(")',
                 lambda m: m.group(1) + relpath + m.group(2), out, count=1)
    title = page_title(rel)
    if title:
        out = re.sub(r'<title>.*?</title>', '<title>' + esc(title) + '</title>', out,
                     count=1, flags=re.S)
    write(path, out)


def rebuild_archives(posts):
    by_month = {}
    for p in posts:
        by_month.setdefault(p['date'][:7], []).append(p)
    months = sorted(by_month.keys(), reverse=True)

    # 总归档
    home = os.path.join(ROOT, 'archives', 'index.html')
    if os.path.exists(home):
        s = read(home)
        s = re.sub(r'目前共计 \d+ 篇文章', '目前共计 ' + str(len(posts)) + ' 篇文章', s)
        secs = []
        for mo in months:
            y, m = mo.split('-')
            secs.append('<h3 class="item section"><a href="/archives/' + y + '">' + y +
                        ' 年</a><small>/</small><a href="/archives/' + y + '/' + m + '">' + m +
                        ' 月</a> <small>( ' + str(len(by_month[mo])) + ' )</small></h3>')
        block = '<!-- GEN_ARCHIVE_START -->' + ''.join(secs) + '<!-- GEN_ARCHIVE_END -->'
        if '<!-- GEN_ARCHIVE_START -->' in s:
            s = re.sub(r'<!-- GEN_ARCHIVE_START -->.*?<!-- GEN_ARCHIVE_END -->',
                       lambda m: block, s, count=1, flags=re.S)
        else:
            s = s.replace('<div class="collapse wrap">', '<div class="collapse wrap">' + block, 1)
        write(home, s)

    # 年归档
    for y in sorted({p['date'][:4] for p in posts}):
        inner = ('<h2 class="item header"><a href="/archives">全部</a> <small>/</small> ' + y +
                 ' 年 <small>归档</small></h2>')
        for mo in [m for m in months if m.startswith(y)]:
            mm = mo.split('-')[1]
            inner += '<h3 class="item section"><a href="/archives/' + y + '/' + mm + '">' + mm + ' 月</a></h3>'
            inner += ''.join(list_item(p) for p in by_month[mo])
        write_index_page(os.path.join('archives', y), 'archive_year.html', inner)
    # 月归档
    for mo in months:
        y, mm = mo.split('-')
        inner = ('<h2 class="item header"><a href="/archives">全部</a> <small>/</small> ' + y +
                 ' 年 ' + mm + ' 月 <small>归档</small></h2>')
        inner += ''.join(list_item(p) for p in by_month[mo])
        write_index_page(os.path.join('archives', y, mm), 'archive_month.html', inner)


def rebuild_categories(posts):
    by = {}
    for p in posts:
        if p['cat']:
            by.setdefault(p['cat'], []).append(p)
    cats = sorted(by.keys())
    home = os.path.join(ROOT, 'categories', 'index.html')
    if os.path.exists(home):
        s = read(home)
        s = re.sub(r'目前共计 \d+ 个分类', '目前共计 ' + str(len(cats)) + ' 个分类', s)
        nodes = ''.join('<div><h2 class="item header"><a itemprop="url" href="/categories/' + quote(c) +
                        '/">' + esc(c) + '</a><small>( ' + str(len(by[c])) + ' )</small></h2></div>'
                        for c in cats)
        s = re.sub(r'(<h2 class="item title">.*?</h2>).*?(</div></div><div id="sidebar")',
                   lambda m: m.group(1) + nodes + m.group(2), s, count=1, flags=re.S)
        write(home, s)
    for c in cats:
        inner = ('<h2 class="item header"><a href="/categories">全部</a> <small>/</small> ' +
                 esc(c) + ' <small>分类</small></h2>')
        inner += ''.join(list_item(p) for p in by[c])
        write_index_page(os.path.join('categories', c), 'category.html', inner)


def rebuild_tags(posts):
    by = {}
    for p in posts:
        for t in p['tags']:
            by.setdefault(t, []).append(p)
    tags = sorted(by.keys())
    home = os.path.join(ROOT, 'tags', 'index.html')
    if os.path.exists(home):
        s = read(home)
        s = re.sub(r'目前共计 \d+ 个标签', '目前共计 ' + str(len(tags)) + ' 个标签', s)
        cloud = ''.join('<a href="/tags/' + quote(t) + '/" style="font-size:' +
                        str(min(22, 16 + len(by[t]) * 2)) + 'px;color:#72cecf">' + esc(t) + '</a> '
                        for t in tags)
        s = re.sub(r'(<h2 class="item title">.*?</h2>)\s*<div class="tag cloud">.*?</div>',
                   lambda m: m.group(1) + '<div class="tag cloud">' + cloud.rstrip() + '</div>',
                   s, count=1, flags=re.S)
        write(home, s)
    for t in tags:
        inner = ('<h2 class="item header"><a href="/tags">全部</a> <small>/</small> ' +
                 esc(t) + ' <small>标签</small></h2>')
        inner += ''.join(list_item(p, tag_page=True) for p in by[t])
        write_index_page(os.path.join('tags', t), 'tag.html', inner)


# ------------------------------------------------------------ 订阅源
def rebuild_feeds(posts):
    def pub(d):
        return datetime.strptime(d, '%Y-%m-%d').strftime('%a, %d %b %Y 12:00:00 +0800')
    def iso(d):
        return d + 'T04:00:00.000Z'

    p = os.path.join(ROOT, 'rss.xml')
    if os.path.exists(p):
        items = []
        for x in posts:
            items.append('        <item>\n'
                         '            <guid isPermalink="true">' + BASE + x['url'] + '</guid>\n'
                         '            <title>' + esc(x['title']) + '</title>\n'
                         '            <link>' + BASE + x['url'] + '</link>\n'
                         '            <pubDate>' + pub(x['date']) + '</pubDate>\n'
                         + ('            <category>' + esc(x['cat']) + '</category>\n' if x['cat'] else '')
                         + '            <description><![CDATA[' + x['summary'] + ']]></description>\n'
                         '        </item>')
        s = read(p)
        block = '<!-- GEN_RSS_START -->\n' + '\n'.join(items) + '\n<!-- GEN_RSS_END -->'
        if '<!-- GEN_RSS_START -->' in s:
            s = re.sub(r'<!-- GEN_RSS_START -->.*?<!-- GEN_RSS_END -->', lambda m: block, s, count=1, flags=re.S)
        else:
            s = s.replace('    </channel>', '    ' + block + '\n    </channel>', 1)
        if posts:
            s = re.sub(r'<lastBuildDate>.*?</lastBuildDate>',
                       '<lastBuildDate>' + pub(posts[0]['date']) + '</lastBuildDate>', s, count=1)
        write(p, s)

    p = os.path.join(ROOT, 'atom.xml')
    if os.path.exists(p):
        entries = []
        for x in posts:
            entries.append('    <entry>\n'
                           '        <id>' + BASE + x['url'] + '</id>\n'
                           '        <title>' + esc(x['title']) + '</title>\n'
                           '        <link rel="alternate" href="' + BASE + x['url'] + '"/>\n'
                           + ('        <category term="' + escq(x['cat']) + '"/>\n' if x['cat'] else '')
                           + '        <content type="html">' + escq(x['summary']) + '</content>\n'
                           '        <updated>' + iso(x['date']) + '</updated>\n'
                           '    </entry>')
        s = read(p)
        block = '<!-- GEN_RSS_START -->\n' + '\n'.join(entries) + '\n<!-- GEN_RSS_END -->'
        if '<!-- GEN_RSS_START -->' in s:
            s = re.sub(r'<!-- GEN_RSS_START -->.*?<!-- GEN_RSS_END -->', lambda m: block, s, count=1, flags=re.S)
        if posts:
            s = re.sub(r'<updated>.*?</updated>', '<updated>' + iso(posts[0]['date']) + '</updated>', s, count=1)
        write(p, s)

    p = os.path.join(ROOT, 'feed.json')
    if os.path.exists(p):
        d = json.load(open(p, encoding='utf-8'))
        d['items'] = [dict(id=BASE + x['url'], url=BASE + x['url'], title=x['title'],
                           date_published=iso(x['date']),
                           content_html='<p>' + escq(x['summary']) + '</p>',
                           tags=x['tags']) for x in posts]
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=4)


# ------------------------------------------------------------ 首页分页
def card_template(home_html):
    i = home_html.find('<div class="segments posts">')
    j = home_html.find('<nav class="pagination"', i)
    if i == -1 or j == -1:
        return None
    m = re.search(r'<article class="item">.*?</article>', home_html[i:j], re.S)
    return m.group(0) if m else None


def fill_card(tpl, p, idx):
    cover = p['cover'] or COVERS[idx % len(COVERS)]
    n = word_count(p)
    wc = f'{n/1000:.1f}k' if n >= 1000 else str(n)
    mins = max(1, round(n / 1000))
    c = tpl
    # 提取模板中的旧 url / 标题 / 日期 / 摘要 / 封面。
    # 注意:旧构建链生成的卡片 url 可能是 '/2026/12/20/slug-xxx/index.html',
    # 正则不能只匹配以 '/' 结尾的路径,否则 10 张卡片会全部复用模板第一张的链接。
    m = re.search(r'href="(/20[0-9][0-9][^"]*)"', c)
    old_url = m.group(1) if m else ''
    m = re.search(r'<h3><a [^>]*>(.*?)</a></h3>', c, re.S)
    old_title = m.group(1) if m else ''
    if old_url:
        c = c.replace(old_url, p['url'])
    if old_title:
        c = c.replace(old_title, esc(p['title']))
    c = re.sub(r'title="创建时间：[^"]*"', 'title="创建时间：' + p['date'] + '"', c)
    c = re.sub(r'(datetime=")[^"]*(")', lambda m: m.group(1) + p['date'] + m.group(2), c)
    c = re.sub(r'(<time[^>]*>)[^<]*(</time>)', lambda m: m.group(1) + p['date'] + m.group(2), c)
    c = re.sub(r'(<div class="excerpt">).*?(</div>)',
               lambda m: m.group(1) + esc(p['summary']) + m.group(2), c, count=1, flags=re.S)
    c = re.sub(r'(<span>)[^<]*(</span> <span class="text">字</span>)',
               lambda m: m.group(1) + wc + m.group(2), c)
    c = re.sub(r'(<span>)\d+ 分钟(</span>)', lambda m: m.group(1) + str(mins) + ' 分钟' + m.group(2), c)
    c = re.sub(r'data-src="[^"]*"', 'data-src="' + cover + '"', c)
    c = re.sub(r'(<div class="meta footer"><span><a href=")[^"]*("[^>]*>)[^<]*(<i class="ic i-flag"></i>)[^<]*(</a>)',
               lambda m: m.group(1) + '/categories/' + quote(p['cat']) + '/' + m.group(2) +
               m.group(3) + esc(p['cat']) + m.group(4), c)
    # 自愈:模板卡片若来自曾被污染的首页,这里强制恢复 more... 按钮,
    # 并清掉封面 <a> 内 <img> 之后误塞入的标题文字
    c = re.sub(r'(<a\b[^>]*class="btn"[^>]*>).*?(</a>)',
               lambda m: m.group(1) + 'more...' + m.group(2), c, count=1, flags=re.S)
    c = re.sub(r'(<a\b[^>]*>\s*<img[^>]*>)[^<]*(</a>)',
               lambda m: m.group(1) + m.group(2), c, count=1, flags=re.S)
    return c


def pagination(cur, total):
    parts = ['<nav class="pagination"><div class="inner">']
    if cur > 1:
        prev = '/' if cur == 2 else f'/page/{cur-1}/'
        parts.append('<a class="extend prev" rel="prev" href="' + prev +
                     '"><i class="ic i-angle-left" aria-label="上一页"></i></a>')
    for p in range(1, total + 1):
        href = '/' if p == 1 else f'/page/{p}/'
        parts.append('<span class="page-number current">' + str(p) + '</span>' if p == cur
                     else '<a class="page-number" href="' + href + '">' + str(p) + '</a>')
    if cur < total:
        parts.append('<a class="extend next" rel="next" href="/page/' + str(cur + 1) +
                     '/"><i class="ic i-angle-right" aria-label="下一页"></i></a>')
    parts.append('</div></nav>')
    return ''.join(parts)


def rebuild_home_pagination(posts):
    home_path = os.path.join(ROOT, 'index.html')
    home = read(home_path)
    tpl_card = card_template(home)
    if tpl_card is None:
        return
    p2 = os.path.join(ROOT, 'page', '2', 'index.html')
    page_shell = read(p2) if os.path.exists(p2) else home
    total = max(1, (len(posts) + PER_PAGE - 1) // PER_PAGE)

    for k in range(1, total + 1):
        shell = home if k == 1 else page_shell
        chunk = posts[(k - 1) * PER_PAGE:k * PER_PAGE]
        cards = ''.join(fill_card(tpl_card, p, (k - 1) * PER_PAGE + i) for i, p in enumerate(chunk))
        i = shell.find('<div class="segments posts">')
        j = shell.find('<nav class="pagination"', i)
        if i == -1 or j == -1:
            continue
        after = shell.find('</nav>', j) + len('</nav>')
        out = shell[:i] + '<div class="segments posts">' + cards + '</div></div>' + \
              pagination(k, total) + shell[after:]
        path = home_path if k == 1 else os.path.join(ROOT, 'page', str(k), 'index.html')
        write(path, out)


def fix_home_sticky(posts):
    """同步首页「置顶文章 / 精选分类」区块:标题跟随 md 更新,失效链接改指最新文章。"""
    if not posts:
        return
    p = os.path.join(ROOT, 'index.html')
    s = read(p)
    by_url = {x['url']: x for x in posts}
    for x in posts:
        by_url[x['url'] + 'index.html'] = x   # 兼容旧构建链的 .../index.html 形式
    first = posts[0]
    i = s.find('<div class="segments sticky">')
    # 只处理「置顶文章 + 精选分类」区块。绝不能越界到 <div class="segments posts">
    # 里的文章卡片:那边有 class="btn" 的 more... 按钮和含 <img> 的封面链接,
    # 一旦被下面的文本替换命中,按钮文字就会变成文章标题(首页红框问题)。
    j = s.find('<div class="segments posts">', i)
    if i == -1 or j == -1:
        return
    seg = s[i:j]
    o = seg
    # 自愈历史污染:旧版脚本曾把置顶卡片的 more... 按钮文字换成标题,
    # 并在封面 <a> 的 <img> 之后塞进标题文字,这里一并还原
    seg = re.sub(r'(<a\b[^>]*class="btn"[^>]*>).*?(</a>)',
                 lambda m: m.group(1) + 'more...' + m.group(2), seg, flags=re.S)
    seg = re.sub(r'(<a\b[^>]*>\s*<img[^>]*>)[^<]*(</a>)',
                 lambda m: m.group(1) + m.group(2), seg, flags=re.S)

    def fix_a(m):
        tag = m.group(0)
        # 按钮 / 含图片的封面链接一律不动,保留 more... 与 <img>
        if 'class="btn"' in tag or '<img' in tag or '<i ' in tag:
            return tag
        hm = re.search(r'href="([^"]+)"', tag)
        if not hm:
            return tag
        u = hm.group(1)
        if not u.startswith('/20'):
            return tag          # 分类/标签等其它链接不动
        post = by_url.get(u)
        if post is None:        # 指向已删文章 → 换成最新文章,避免死链
            post = first
            tag = tag.replace(u, first['url'])
        tag = re.sub(r'title="[^"]*"', 'title="' + escq(post['title']) + '"', tag)
        # 只替换纯文本型链接内容,不碰内部还有标签的
        tag = re.sub(r'(>)([^<]*)(</a>)',
                     lambda x: x.group(1) + esc(post['title']) + x.group(3), tag)
        return tag

    seg = re.sub(r'<a\b[^>]*>.*?</a>', fix_a, seg, flags=re.S)
    # 置顶卡片的摘要跟随其对应文章(不一定是第一篇)
    hm = re.search(r'href="(/20[0-9][0-9][^"]*)"', seg)
    top = by_url.get(hm.group(1)) if hm else None
    m = re.search(r'(<div class="excerpt">)(.*?)(</div>)', seg, re.S)
    if m and top and m.group(2) != esc(top['summary']):
        seg = seg[:m.start(2)] + esc(top['summary']) + seg[m.end(2):]
    if seg != o:
        write(p, s[:i] + seg + s[j:])


# ------------------------------------------------- 全站外壳(计数/随机文章)
def rebuild_shell(posts):
    n_posts = len(posts)
    n_cats = len({p['cat'] for p in posts if p['cat']})
    n_tags = len({t for p in posts for t in p['tags']})
    lis = []
    for p in posts[:6]:
        cat = p['cat']
        lis.append('<li class="item"><div class="breadcrumb"><a href="/categories/' + quote(cat) +
                   '/" title="分类于 ' + esc(cat) + '">' + esc(cat) + '</a></div><span><a href="' +
                   p['url'] + '" title="' + escq(p['title']) + '">' + esc(p['title']) + '</a></span></li>')
    rpost = '<div class="rpost pjax"><h2>随机文章</h2><ul>' + ''.join(lis) + '</ul></div>'

    for fp in all_pages():
        s = read(fp)
        o = s
        s = re.sub(r'(<div class="item posts"><a href="/archives/"><span class="count">)\d+',
                   lambda m: m.group(1) + str(n_posts), s, count=1)
        s = re.sub(r'(<div class="item categories"><a href="/categories/"><span class="count">)\d+',
                   lambda m: m.group(1) + str(n_cats), s, count=1)
        s = re.sub(r'(<div class="item tags"><a href="/tags/"><span class="count">)\d+',
                   lambda m: m.group(1) + str(n_tags), s, count=1)
        # 必须精确匹配到 </ul></div>:rpost 内部 li 含 <div class="breadcrumb">,
        # 用 .*?</div> 会在第一个内层 div 处截断
        s = re.sub(r'<div class="rpost pjax"><h2>随机文章</h2><ul>.*?</ul></div>',
                   lambda m: rpost, s, count=1, flags=re.S)
        if s != o:
            write(fp, s)


def rebuild_post_nav(posts):
    """日期升序:ps[i-1] 为上一篇(更旧),ps[i+1] 为下一篇(更新)"""
    ps = sorted(posts, key=lambda x: (x['date'], x['slug']))
    for i, p in enumerate(ps):
        fp = os.path.join(ROOT, p['url'].strip('/'), 'index.html')
        if not os.path.exists(fp):
            continue
        s = read(fp)
        prev = ps[i - 1] if i > 0 else None
        nxt = ps[i + 1] if i < len(ps) - 1 else None

        def nav_a(q, idx, rel):
            typ = '上一篇' if rel == 'prev' else '下一篇'
            return ('<a href="' + q['url'] + '" itemprop="url" rel="' + rel +
                    '" data-background-image="' + COVERS[idx % len(COVERS)] + '" title="' +
                    escq(q['title']) + '"><span class="type">' + typ +
                    '</span> <span class="category"><i class="ic i-flag"></i> ' +
                    esc(q['cat']) + '</span><h3>' + esc(q['title']) + '</h3></a>')

        new_nav = ('<div class="post-nav"><div class="item left">' +
                   (nav_a(prev, i - 1, 'prev') if prev else '') + '</div><div class="item right">' +
                   (nav_a(nxt, i + 1, 'next') if nxt else '') + '</div></div>')
        s = re.sub(r'<div class="post-nav">.*?</div></div>', lambda m: new_nav, s, count=1, flags=re.S)
        qm = re.search(r'<ul id="quick">(.*?)</ul>', s, re.S)
        if qm:
            q = qm.group(1)
            q = re.sub(r'<li class="prev pjax">.*?</li>',
                       '<li class="prev pjax">' + (('<a href="' + prev['url'] +
                        '" rel="prev" title="上一篇"><i class="ic i-chevron-left"></i></a>') if prev else '') + '</li>',
                       q, count=1, flags=re.S)
            q = re.sub(r'<li class="next pjax">.*?</li>',
                       '<li class="next pjax">' + (('<a href="' + nxt['url'] +
                        '" rel="next" title="下一篇"><i class="ic i-chevron-right"></i></a>') if nxt else '') + '</li>',
                       q, count=1, flags=re.S)
            s = s[:qm.start(1)] + q + s[qm.end(1):]
        write(fp, s)


# ------------------------------------------------------------ 搜索索引
def rebuild_search_index(posts):
    items = []
    for p in posts:
        fp = os.path.join(ROOT, p['url'].strip('/'), 'index.html')
        if not os.path.exists(fp):
            continue
        s = read(fp)
        i = s.find('<div class="body md"')
        j = s.find('</div><footer>', i)
        body = re.sub(r'<[^>]+>', ' ', s[i:j]) if i != -1 and j != -1 else ''
        body = re.sub(r'\s+', ' ', body).strip()
        items.append(dict(title=p['title'], path=p['url'].strip('/') + '/index.html',
                          categories=p['tags'] or p['cats'], content=body[:4000], date=p['date']))
    json.dump(items, open(os.path.join(ROOT, 'search-index.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))


# ---------------------------------------------------------------- 主流程
def main():
    posts = read_md_posts()
    render_posts(posts)
    removed = prune_orphans(posts)
    rebuild_archives(posts)
    rebuild_categories(posts)
    rebuild_tags(posts)
    rebuild_feeds(posts)
    rebuild_home_pagination(posts)
    fix_home_sticky(posts)
    rebuild_shell(posts)
    rebuild_post_nav(posts)
    rebuild_search_index(posts)
    print(f'CMS 全站重建完成:{len(posts)} 篇文章,清理 {len(removed)} 个孤儿路径,'
          f'{len(set(p["cat"] for p in posts if p["cat"]))} 分类,'
          f'{len(set(t for p in posts for t in p["tags"]))} 标签')
    if removed:
        for r in removed[:20]:
            print('  - 已删除', r)


if __name__ == '__main__':
    main()
