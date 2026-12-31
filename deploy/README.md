# 113 官网部署

## 当前发布

- 正式地址：中文 **https://www.quukk.com/**；英文 **https://www.quukk.com/en/**。
- 发布日期：2026-10-25（Asia/Shanghai）。
- 内容基线：`a9ccd27aa40fb3a280d2005d81e3b2d34a4b025b`；当前版本包含后续产品名称、官网链接、完整中英文切换及产品能力与使用示例版式更新。
- 发布版本：`20261025-product-stories`，只发布 `dist/` 的 37 个静态文件。前一版本 `20261025-bilingual` 及更早版本保留供回滚。
- 服务器：`113.249.120.24`；复用本机已建立的 SSH 连接，未在项目文件中保存密码。
- 发布目录：`/var/www/quukk-company/releases/20261025-product-stories/`。
- 当前目录：`/var/www/quukk-company/current`，符号链接指向上述版本。
- Nginx 配置：`/etc/nginx/sites-available/quukk-company`，启用链接 `/etc/nginx/sites-enabled/zz-quukk-company`。
- 本地配置副本：`nginx-quukk-company.conf`。
- 变更前 Nginx 备份及文件校验清单：`/var/backups/quukk-company/20261025T081500Z-a9ccd27/`。

## 入口与域名

公网 `www.quukk.com:443` → 既有入口 `47.108.85.222` → `113.249.120.24:8484` → 本站 Nginx 虚拟主机。本次未改 DNS、入口服务器、防火墙或既有产品配置。

Google 与 Cloudflare DoH 均确认 `www.quukk.com`、`quukk.com` 的 A 记录为 `47.108.85.222`，无 AAAA/CNAME，TTL 600 秒。带唯一探测参数的公网请求出现在 113 的访问日志中，来源为 47，确认实际转发路径。

此前 `www.quukk.com` 命中默认站点，返回 SuperWagie 页面；新增专属主机后返回本公司的主页。配置文件按 `zz-` 排序，保留既有监听端口的默认站点顺序。

复用服务器已有 `*.quukk.com` 证书，公网验证信任链和域名成功，有效期至 2026-12-15。该证书**不覆盖裸域 `quukk.com`**，因此本次正式地址采用 `www.quukk.com`。没有为裸域申请新证书；裸域 HTTPS 尚未启用。现有证书更新由原维护流程负责，本次没有新增自动续期。

Nginx 的 80/7680 虚拟主机已配置跳转至 HTTPS www，服务器本机测试返回 301。但公网入口 80 当前连接超时，未宣称公网 HTTP 跳转可用。发布地址请使用完整 HTTPS URL。113 公网 80/443 直接探测也未成功，沿用现有入口，不能直接把 DNS 改到 113。

## 验收

- 全部 37 个发布文件在 113 通过 SHA-256 校验。
- 公网 HTTPS 中文首页 200，内容与本地 `dist/index.html` 完全一致；SHA-256：`1f7f1a4c912a6c3600e43c8f9b4fc4734c8e248cbc2355e9d639b02c0576136c`。
- 英文首页 SHA-256：`1a6e7b4cdf6394d41bba2e20c9ced6fd8ba7104c0d0c5331f352034280c644a7`。两套首页、品牌页、语言 JS/CSS 和应用 JS 的公网响应均与本地逐字节一致。
- 五款产品主图、虾说讨论示例、JavaScript 和三个 CSS 均返回 200，类型正确。
- 独立检查确认 SuperWagie、AgentWiki、UniHub、LLMRouter 首页仍返回各自产品内容，未被主站覆盖。
- 浏览器打开正式 HTTPS 域名，标题、导航、产品内容和联系邮箱 `quukk2026@agent.qq.com` 正确；首次上线截图见 `evidence/www-quukk-homepage.jpg`。
- Nginx 配置检查无错误、无警告，平滑 reload 后服务 active。首次 reload 后紧接的请求仍命中旧 worker，随后本机和公网复核均返回新站点。
- 不存在的资源返回 404；静态资源采用 `no-cache` 重新验证，避免稳定文件名导致更新后仍显示旧版本。

## 产品名称更新验收（2026-10-25）

五款应用统一为犇马 SuperWagie、天枢 AgentWiki、璇玑 XuanGene、灵犀 LingXi、虾说 ClawMessenger；犇马官网采用 `https://www.superwagie.com/`，天枢采用 `https://AgentWiki.quukk.com/`。同步首屏索引、产品标题、SEO 描述、无障碍说明、截图弹窗和动态场景推荐。真实产品截图内容保留。

本地 1440 和 390 像素检查无水平溢出；管理知识场景切换后显示天枢和灵犀的双语名称与链接。正式站点浏览器复核五款名称正确、无控制台错误。公网返回的 HTML、JS 和两个修改过的 CSS 与本地逐字节一致。发布通过原子替换 `current` 链接完成，未改 Nginx 配置。

## 产品介绍更新验收（2026-10-25）

新增中英文各 15 条能力说明、5 个使用示例，截图改为桌面辅助配图；手机将功能与示例放在截图之前。保持五款应用与两款支撑平台的原有层级，保留全部截图放大、虾说视图切换及语言切换。

在 IAB 中验证 1440/768/390/320 像素中英文无水平溢出；实测截图切换、弹窗 Escape 关闭及双语锚点保留。公网 HTTPS 所有 37 个静态文件与本地逐字节一致，浏览器确认两种语言均显示 15 条能力与 5 个示例。通过原子替换 `current` 完成静态发布，未修改 Nginx 或入口配置；清单位于 `/var/backups/quukk-company/20261025-product-stories/SHA256SUMS`。

## 更新与回滚

双语版本新增 `/en/` 静态目录。Nginx 本站虚拟主机加上 `absolute_redirect off`，保证 `/en` 的补斜线跳转为相对地址 `/en/`，不泄露后端入口的 `:8484` 端口。已验证公网 `/en?ref=homepage` 返回 301、`Location: /en/?ref=homepage`。本次变更前配置及发布清单位于 `/var/backups/quukk-company/20261025-bilingual/`。

正式站点已实测中文 → EN、再次访问根地址恢复英文、英文 → 中文；未出现控制台错误。详细语言行为和响应式检查见项目 README。

将新的 `dist/` 上传到全新的 `releases/<版本>/` 目录，校验内容、目录权限和文件权限后，用临时链接加 `mv -Tf` 原子替换 `current`。相同 root 下更新静态文件不必 reload Nginx。保存旧版本，便于同样方式恢复链接。

若要撤销本次新增虚拟主机，只移除 `/etc/nginx/sites-enabled/zz-quukk-company` 这一条启用链接，执行 `nginx -t`，检查成功后 `systemctl reload nginx`。不要直接覆盖整个 Nginx 备份，以免覆盖其他产品后续配置。站点文件保留供恢复使用。

共享目录 `/var/www/quukk` 服务于其他应用，本次没有改动；官网使用独立 `/var/www/quukk-company`。

## SEO 静态文件准备（2026-11-08）

本次将已核查的生产静态文件基线完整同步到仓库 `dist/`，包含 CSS、JavaScript 和图片资源。四个中英文页面更新搜索与分享元信息、语言互链及 JSON-LD；首页页脚新增品牌页入口。

新增公开抓取文件：

- `dist/robots.txt`，发布路径 `/robots.txt`，声明 `https://www.quukk.com/sitemap.xml`。
- `dist/sitemap.xml`，发布路径 `/sitemap.xml`，包含中文与英文首页、品牌页四个规范 URL 及语言互链。

部署时完整发布 `dist/`，继续保留 `design/`、`deploy/` 等仓库文件在发布目录之外。发布后核查上述两条路径返回 200、内容类型正确，四页 canonical、hreflang、JSON-LD 和本地资源引用与发布文件一致。搜索收录与流量结果需通过站长平台核实。

本节记录仓库静态文件准备状态；裸域 `quukk.com` 的公网 TLS 与入口配置验收由对应运维记录确认。

## 虾说链接更新（2026-11-11）

中英文产品卡片中的“探索虾说 ClawMessenger / Explore ClawMessenger”、场景推荐动态链接及初始场景推荐，统一由旧地址切换为 **https://clawmessenger.quukk.com/**。

- 当前发布：/var/www/quukk-company/releases/20261111-clawmessenger-link-115354。
- 原发布：/var/www/quukk-company/releases/20261108-seo-143838，完整保留用于回退。
- 服务器操作记录：/var/www/quukk-company/operations/20261111-clawmessenger-link-115354。
- 仅 index.html、en/index.html、app.js 三个文件发生变化；从原版本复制后覆盖，共 48 个发布文件。
- 公网中文首页、英文首页和 app.js 返回 200，且与本地发布文件 SHA-256 一致；旧链接已移除。
- 中英文 HTML 各包含两处新链接，app.js 的场景动态推荐包含一处新链接。新域名首页 TLS 校验通过并返回 200。
- Nginx 配置未修改，也没有重载服务。回退时将 current 原子指回 20261108-seo-143838，并清除浏览器缓存后复核。

## Google Analytics 4 接入（2026-12-25）

- GA4 账号 `itsmarter`（账号 ID `7477941`）下新建独立媒体资源 `quukk.com`（媒体资源 ID `571586238`），未复用原有的空测试资源 `gemini-test-3edf6`。
- 网站数据流：`https://www.quukk.com`，数据流 ID `16624662168`，衡量 ID `G-5QZ8FTGRSQ`，已开启增强型衡量（网页浏览、滚动、出站点击等）。
- 实现方式：30 个 `dist/**/*.html` 页面均在 `<meta charset="utf-8">` 之后、`<title>` 之前内联同一份标准 `gtag.js` 代码，不依赖 GTM。`scripts/build-agent-assets.py` 幂等注入，`scripts/verify-seo.py` 校验每页恰好一份且位于前 1024 字节编码声明之后。
- 当前发布目录：`/var/www/quukk-company/releases/20261225-ga4-a6e628f`，共 161 个文件，`current` 已通过临时软链接加 `mv -Tf` 原子切换，Nginx 配置未改动。
- 原发布目录：`/var/www/quukk-company/releases/20261223-hero-motion-27afc1c`（回滚时执行 `ln -s /var/www/quukk-company/releases/20261223-hero-motion-27afc1c /var/www/quukk-company/current.rollback && mv -Tf /var/www/quukk-company/current.rollback /var/www/quukk-company/current`）。
- 验收结果：公网 30 个 HTML 地址全部返回 200 且与本地 `dist/` 逐字节一致；真实 Chrome 抓包确认 `gtag/js` 返回 200、`page_view` 与 `scroll` 事件 POST 到 `google-analytics.com/g/collect` 返回 204，GA「实时概览」已出现中英文页面浏览数据。

## 英文首页同步 AgentOrg v8 及全站森林绿视觉统一（2026-12-26）

- PR：`NeoMei/quukk-site#17`，合并基线 `3a42f96`。
- 变更内容：
  - `dist/en/index.html` 完整升级至 AgentOrg v8 竹林溪水版（共用 `agentorg.css` + `agentorg.js`、WebGL 实时风吹竹影与河面波纹、三组人机协作总图、门店试点五步交互对话、四大行业场景流向图、五款应用展台、三款基础平台及 `#other` 其他商用产品视图）。
  - `dist/agentorg.js` 双语化（对话展开、移动菜单、截图放大、返回链接、`#other` 标题及中英文同锚点一对一互跳，保留旧英文锚点兼容跳转）；`dist/agentorg.css` 增加英文排版字距、741–1080px 产品导航双行自适应与移动端平行分叉纵向流向图适配。
  - 新增松绿主色品牌标志 `quukk-logo-ai-pine.svg`、`quukk-symbol-ai-pine.svg` 并同步更新 `favicon.svg`；将 `/products/`、`/en/products/`、全部 22 个中英文单品详情页、`/glossary.html`、`/en/glossary.html`、`/brand.html`、`/en/brand.html` 统一升级为 AgentOrg v8 森林绿视觉体系。
- 当前发布目录：`/var/www/quukk-company/releases/20261226-en-v8-green-3a42f96`，共 163 个文件，通过临时软链接加 `mv -Tf` 原子切换 `current`，Nginx 配置未改动。
- 原发布目录：`/var/www/quukk-company/releases/20261225-ga4-a6e628f`（回滚命令：`ln -s /var/www/quukk-company/releases/20261225-ga4-a6e628f /var/www/quukk-company/current.rollback && mv -Tf /var/www/quukk-company/current.rollback /var/www/quukk-company/current`）。

## 全站 Agent 友好（GEO）与 Markdown 内容协商升级（2026-12-27）

- 变更内容：
  - `data/agent-products.json` 与 `scripts/build-agent-assets.py`：将全站 11 款正式产品（暂不纳入尚在打磨的灵指 TouchLink）状态由 `public_description` 升级为 `production`（`last_verified: 2026-12-27`），移除自我降权免责话术；新增中英文定价/免费门槛（`pricing_zh` / `pricing_en`）、外部主流竞品选型对比（`external_comparison_zh` / `external_comparison_en`）与 4 组外部品类问答（共 9 组选型 Q&A），同步犇马 `v2.8.10`、万流三协议 + 六大模态、百源按产品隔离 Streamable HTTP MCP。
  - 新增全站逐页 `.md` 镜像（`index.md`、`products/index.md`、`brand.md`、`glossary.md` 及 `/en/` 对应 Markdown）、A2A Agent Card `dist/.well-known/agent.json` 与 IndexNow 校验文件 `dist/8f4b2c1d9e7a3b5ca1e2d3c4b5a69788.txt`；`dist/robots.txt` 增补 `Sogou web spider`、`Sogou inst spider`、`360Spider`。
  - `deploy/nginx-quukk-company.conf`：配合 `/etc/nginx/conf.d/01-quukk-markdown-negotiation.conf` 开启 `Accept: text/markdown` 内容协商（附 `Vary: Accept` 与 `Content-Signal`），放行 `/.well-known/` 公开标准发现文件（未知路径由 `403` 修正为 `404`）。
- 当前发布目录：`/var/www/quukk-company/releases/20261227-geo-agent-readiness`，通过临时软链接加 `mv -Tf` 原子切换 `/var/www/quukk-company/current`，同步更新 `/etc/nginx/sites-available/quukk-company` 并平滑 reload Nginx。
- 原发布目录：`/var/www/quukk-company/releases/20261226-en-v8-green-3a42f96`（回滚命令：`ln -s /var/www/quukk-company/releases/20261226-en-v8-green-3a42f96 /var/www/quukk-company/current.rollback && mv -Tf /var/www/quukk-company/current.rollback /var/www/quukk-company/current`，Nginx 配置备份于 `/var/backups/quukk-geo-20261227/quukk-company.nginx.bak`）。
- 验收结果：`verify-agent-friendly-site.py`（11 款产品）与 `verify-seo.py`（30 个 HTML 页面）全量通过；公网 `Accept: text/markdown` 返回 `200 text/markdown; charset=utf-8`，`/.well-known/agent.json` 返回 `200 application/json`，33 个权威 URL 推送 IndexNow 返回 `202 Accepted`。

## 英文站产品截图英文化发布（2026-12-29）

- PR：`NeoMei/quukk-site#22`，合并基线 `c0cb273`。
- 变更内容：
  - 为 `data/agent-products.json` 中的 5 款重点产品新增 `preview_image_en`，更新 `preview_caption_en`，并扩展 `scripts/build-agent-assets.py` 的 `localized_preview_image()` 与 `PREVIEW_DIMENSIONS`，使英文页 `<img>`、`data-full-image`、`og:image`、`twitter:image` 与 JSON-LD `image` 全部指向英文截图，中文站继续保留原有中文截图。
  - 新增 5 张英文截图：`workspace-en.png`（2720×1640，官方英文站实抓）、`superwagie-current-en.jpg`（1440×900）、`ask-en.png`（2880×1800）、`agentsbb-en.jpg`（1800×1003，无报错示例）与 `xuangene-chippulse-en.jpg`（1920×1080）。
  - 同步更新 `dist/en/index.html` 并重新生成 `dist/en/products/{index,superwagie,agentwiki,xuanji,knowisp,agentbb}.html`。
- 当前发布目录：`/var/www/quukk-company/releases/20261229-en-screenshots-c0cb273`，通过临时软链接加 `mv -Tf` 原子切换 `/var/www/quukk-company/current`，Nginx 配置未改动。
- 原发布目录：`/var/www/quukk-company/releases/20261227-geo-agent-readiness`（回滚命令：`ln -s /var/www/quukk-company/releases/20261227-geo-agent-readiness /var/www/quukk-company/current.rollback && mv -Tf /var/www/quukk-company/current.rollback /var/www/quukk-company/current`）。
- 验收结果：公网 13 个关键 URL（中文首页、英文首页、英文产品目录、5 个英文单品详情页及 5 张新英文截图）全部返回 `200` 且与本地 `dist/` SHA-256 逐字节一致，英文页无旧中文截图残留。

## 英文站残留中文清理发布（2026-12-29）

- PR：`NeoMei/quukk-site#23`，合并基线 `f4c8243`。
- 变更内容：
  - 移除 `dist/en/index.html` 中全部 11 款产品标题旁的内联中文副标（`UniHub 归一`、`LLMRouter 万流`、`APIRouter 百源`、`SuperWagie 犇马`、`AgentWiki 天枢`、`Knowisp 灵犀`、`AgentsBB 虾说`、`XuanGene 璇玑`、`Tender Radar 估界`、`BiddingInfo 标讯雷达`、`SongReborn 扒带猫`）。
  - 移除 `dist/en/glossary.html` 中 `Agentor`、`AgentOrg` 标题旁的中文副标。
  - 在 `data/agent-products.json` 为 11 款产品补齐 `limits_en`，并在 `scripts/build-agent-assets.py` 中使英文详情页（HTML / Markdown / JSON）渲染 `limits_en`，修复此前 `Limits & boundaries` 显示中文的问题。
- 当前发布目录：`/var/www/quukk-company/releases/20261229-en-no-cjk-f4c8243`，原子软链接切换，未改 Nginx 配置。
- 原发布目录：`/var/www/quukk-company/releases/20261229-en-screenshots-c0cb273`。
- 验收结果：公网 10 个英文核心页面全部返回 `200` 且 SHA-256 与本地逐字节一致，除顶部 `中文 / EN` 语言切换外可见中文字符残留为 `0`。

## 犇马 SuperWagie v2.8.28 版本同步发布（2026-12-31）

- PR：`NeoMei/quukk-site#24`，合并基线 `e109808`。
- 变更内容：
  - 将 `data/agent-products.json` 与 `README.md` 中犇马 SuperWagie 的 `software_version` 由 `v2.8.10` 更新为 `v2.8.28`，`last_verified` 更新为 `2026-12-31`。
  - 通过 `scripts/build-agent-assets.py` 重新生成中英文首页、产品目录、犇马详情页（HTML / Markdown / JSON）、`agent-manifest.json`、`llms-full.txt` 与 `sitemap.xml`。
- 当前发布目录：`/var/www/quukk-company/releases/20261231-sw2828-e109808`，原子软链接切换，未改 Nginx 配置。
- 原发布目录：`/var/www/quukk-company/releases/20261229-en-no-cjk-f4c8243`（回滚命令：`ln -s /var/www/quukk-company/releases/20261229-en-no-cjk-f4c8243 /var/www/quukk-company/current.rollback && mv -Tf /var/www/quukk-company/current.rollback /var/www/quukk-company/current`）。
- 验收结果：`verify-agent-friendly-site.py`（11 款产品）与 `verify-seo.py`（30 个 HTML 页面）全量通过；公网 11 个关键中英文页面、JSON、Manifest 与 Sitemap 全部返回 `200` 且与本地 `dist/` SHA-256 逐字节一致。
