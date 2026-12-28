# Russian Cat · Content Studio 使用说明

地址：`https://mybookstores.github.io/admin/`

## 为什么不用 Decap CMS

Decap CMS 的 `github` backend 登录时硬编码走 `api.netlify.com/auth`，而 Netlify 已下线 Identity 和公共 OAuth 代理，GitHub Pages 上会 404。要用它必须自建 OAuth 代理（Cloudflare Worker / Vercel）。

这个后台改为**纯前端 + GitHub Contents API**，用你自己的 GitHub Personal Access Token（PAT）登录，无需任何 OAuth 代理或服务器，稳定可靠。仍然是单文件、零依赖、零 CDN 资源。

## 首次使用（约 1 分钟）

1. 打开 https://github.com/settings/tokens/new
2. Note 填 `Russian Cat CMS`，Expiration 选 `No expiration`（或较长）
3. 勾选 **`repo`**（完整仓库读写权限）
4. 点 **Generate token**，复制 `ghp_` 开头的字符串
5. 打开 `https://mybookstores.github.io/admin/`，粘贴 Token 点「连接并加载文章」

Token 只保存在你本机浏览器（localStorage），不上传任何第三方服务器；失效时会自动清除并提示重新粘贴。

## 界面

左侧导航分「工作区」（概览 / 文章 / 媒体库 / 设置）与「按年份 / 按分类」快捷筛选，底部是连接状态、深浅色切换与退出。

### 概览
文章总数、分类数、标签数、当月新增；近 18 个月发布节奏柱状图；Top 8 标签；最近更新的 6 篇文章（点击直接进编辑）。所有数字来自 `content/posts/*.md`，不使用假数据。

### 文章
- 搜索标题 / 分类 / 标签 / 摘要，按年份、分类筛选
- 按日期、标题、字数排序，可切换升降序
- 表格视图与卡片视图切换（卡片视图带封面缩略）
- 行内操作：编辑、查看线上文章页、删除（自定义确认弹窗）

### 媒体库
读取 `images/uploads/` 真实文件列表，展示缩略图与体积，一键复制同源路径 `/images/uploads/xxx` 用于封面或正文。上传直接走 Contents API。

### 设置
GitHub 账号、Token 掩码、仓库 / 分支 / 内容目录、发布链路说明、快捷键表，以及清除 Token。

### 编辑器
- **双栏 Markdown + 实时预览**（零依赖的轻量渲染器，支持标题、列表、引用、围栏代码块、链接、图片、粗斜体、行内代码），可切换「分栏 / 仅编辑 / 仅预览」
- **草稿自动备份**：输入后 700ms 写入 localStorage，重新打开同一篇文章时提示恢复或丢弃；保存成功后自动清除
- 底部状态条：字数、行数、预计阅读时长、快捷键提示
- 自定义删除确认弹窗，替代原生 `confirm`

### 快捷键

| 快捷键 | 作用 |
| --- | --- |
| `⌘/Ctrl + K` | 命令面板（搜索文章 / 跳转视图 / 新建 / 切主题 / 同步） |
| `⌘/Ctrl + S` | 保存并发布 |
| `C` | 新建文章（非输入态，Linear 风格单键） |
| `/` | 聚焦文章搜索 |
| `Esc` | 关闭浮层或返回列表 |

> 不使用 `⌘/Ctrl + N`：这是浏览器保留的新窗口快捷键，网页无法拦截。

## 设计参考

界面语言参考了以下高星开源项目与产品的设计共识，而非照搬某个模板：

- **Sveltia CMS**（3.2k★，Decap 的现代重写）：双栏编辑 + 实时预览、草稿自动备份、键盘快捷键、深色模式、即时全文搜索
- **Decap CMS**（19.5k★）与 **Strapi Design System**（70k★）：侧栏导航 + 集合列表 + 状态反馈的 CMS 信息架构，一致的对比度与组件规范
- **Directus**（38k★）、**TinaCMS**（13.9k★）：数据密集但不拥挤的表格/网格视图与内容工作台布局
- **Linear / Vercel Dashboard**：克制的中性色阶、单一强调色、细边框、极轻阴影、命令面板与键盘优先

落地约束：干净浅色底、无渐变、无外部字体或图标库（图标为内联 SVG symbol）、卡片固定高度 + 内部滚动且默认隐藏滚动条，深浅色双主题。品牌色取自博客樱花主题的低饱和玫瑰，仅用于激活态与极少量点缀。

## 功能与发布链路（未改动）

- **保存**：写入 `content/posts/*.md` 并提交到 `main`，触发 `.github/workflows/build.yml`；构建脚本 `tools/cms_rebuild.py` 以 md 为唯一真相源，同步文章页、首页分页、归档、分类、标签、订阅源、搜索索引、侧栏计数、随机文章、上下篇导航，约 1 分钟生效
- **同日多篇**：新建文章按日期生成 slug，若当天已有文章会自动追加 `-2` / `-3` 后缀，不会覆盖已有文章
- **标签 / 分类**：保存时逐项 trim，避免前导空格凭空生成新标签页
- **图片上传**：单张限制 900KB（GitHub Contents API 限制），封面使用同源相对路径
- **错误提示**：401 / 403 / 404 / 409 / 422 均有中文说明，Token 失效时清除本地缓存

## 提交身份

所有由后台提交的内容，作者均为 Token 所属 GitHub 账号（`mybookstores`），不带任何 AI 署名；GitHub Actions 构建提交也固定为 `mybookstores`。

## 分支

- `main`：新版博客（GitHub Pages 部署源，线上主页）
- `hexo-original`：原 Hexo 博客完整备份
