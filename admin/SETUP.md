# Russian Cat 文章管理后台

地址：`https://mybookstores.github.io/admin/`

## 为什么不用 Decap CMS

Decap CMS 的 `github` backend 登录时硬编码走 `api.netlify.com/auth`，而 Netlify 已下线 Identity 和公共 OAuth 代理，GitHub Pages 上会 404。要用它必须自建 OAuth 代理（Cloudflare Worker / Vercel）。

这个后台改为**纯前端 + GitHub Contents API**，用你自己的 GitHub Personal Access Token（PAT）登录，无需任何 OAuth 代理或服务器，稳定可靠。

## 首次使用（约 1 分钟）

1. 打开 https://github.com/settings/tokens/new
2. Note 填 `Russian Cat CMS`，Expiration 选 `No expiration`（或较长）
3. 勾选 **`repo`**（完整仓库读写权限）
4. 点 **Generate token**，复制 `ghp_` 开头的字符串
5. 打开 `https://mybookstores.github.io/admin/`，粘贴 Token 点「登录并加载文章」

Token 只保存在你本机浏览器（localStorage），不上传任何第三方服务器。

## 功能

- **文章列表**：按日期倒序，搜索标题/分类/标签
- **新建 / 编辑**：标题、日期、分类、标签、摘要、封面、Markdown 正文
- **删除**：带确认
- **图片上传**：上传到 `images/uploads/`，自动填入封面
- **自动发布**：保存后提交到 `content/posts/*.md`，触发 `.github/workflows/build.yml`；构建脚本 `tools/cms_rebuild.py` 以 md 为唯一真相源，同步文章页、首页分页、归档、分类、标签、订阅源、搜索索引、侧栏计数、随机文章、上下篇导航，约 1 分钟生效
- **同日多篇**：新建文章按日期生成 slug，若当天已有文章会自动追加 `-2` / `-3` 后缀，不会覆盖已有文章
- **图片上传**：单张限制 900KB（GitHub Contents API 限制），封面使用同源相对路径

## 提交身份

所有由后台提交的内容，作者均为 Token 所属 GitHub 账号（`mybookstores`），不带任何 AI 署名；GitHub Actions 构建提交也固定为 `mybookstores`。

## 分支

- `main`：新版博客（GitHub Pages 部署源，线上主页）
- `hexo-original`：原 Hexo 博客完整备份
