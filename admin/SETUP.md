# Decap CMS 后台

后台地址：`https://mybookstores.github.io/admin/`

OAuth 已配置完成（Client ID 已填入 `admin/config.yml`，PKCE 模式），直接访问上面的地址用 GitHub 账号 `mybookstores` 登录即可。

文章已全部导出为 `content/posts/*.md`，在后台登录后即可在线新增/编辑/删除文章。保存后 GitHub Actions 会自动把 Markdown 渲染成主题 HTML 并同步首页、分页、搜索索引，全程无需手动操作。

## 为什么还需要一步配置？

Decap CMS 用 GitHub 登录需要你在 GitHub 上创建一个 **OAuth App**（GitHub 不允许通过 API 自动创建，必须网页手动点几下）。拿到 `Client ID` 填进配置即可，无需 Client Secret（PKCE 模式）。

## 步骤

1. 打开 https://github.com/settings/developers → **OAuth Apps** → **New OAuth App**
2. 填写：
   - **Application name**：`Russian Cat CMS`（随意）
   - **Homepage URL**：`https://mybookstores.github.io`
   - **Authorization callback URL**：`https://mybookstores.github.io/admin/`
   - 勾选 **Enable Device Flow**（可选，方便 CLI）
3. 点 **Register application**，复制生成的 **Client ID**（一串 `Ov23li...` 开头）
4. 把 Client ID 填到 `admin/config.yml` 的 `oauth_client_id` 字段，提交到 main 分支。可以让我帮你填，或直接用 GitHub 网页编辑该文件。

完成后来 `https://mybookstores.github.io/admin/`，用你的 GitHub 账号 `mybookstores` 登录即可管理文章。

## 分支说明

- `main`：新版博客（GitHub Pages 部署源，线上主页）
- `hexo-original`：原 Hexo 博客完整备份，随时可查看或切回

## 提交身份

所有提交（含 GitHub Actions 自动构建）均使用 `mybookstores <103930560+mybookstores@users.noreply.github.com>`，不带任何 AI 署名或 Co-authored-by。
