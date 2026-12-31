# quukk 公司主页

中英文双语响应式公司主页（AgentOrg v8 森林溪水版），围绕智能组织（AgentOrg）与智人（Agentor）展示五款核心协作应用、三款垂直商用应用与三款统一基础设施底座。纯 HTML、CSS、JavaScript，无构建依赖。

## 本地查看

在本目录执行：

```sh
python3 -m http.server 4173 --bind 127.0.0.1 --directory dist
```

打开 http://127.0.0.1:4173/ 。正式部署目录为 `dist/`。资源路径相对网站根目录，因此请通过 HTTP 服务器打开。

## 文件

- `dist/index.html`、`dist/en/index.html`：中英文 AgentOrg v8 首页（竹林溪水 WebGL 动态首屏、人机配对协作总图、「20 家门店试点」五步交互对话、四大行业场景流向图、五款应用展台、三款基础平台与 `#other` 其他商用产品视图）。
- `dist/agentorg.css`、`dist/agentorg.js`：中英文首页共用响应式森林绿视觉样式、动态 SVG 流向连线、双语交互控制与首屏 WebGL 光影水波渲染。
- `dist/products/index.html`、`dist/en/products/index.html`：中英文全系 11 款产品列表与渠道推广目录页（`/products/` 与 `/en/products/`），按重点推广应用、行业与创作应用、支撑底座三大分区展示产品定位、适用客群、核心卖点、对比矩阵、直达链接与归一合伙人推广入口。
- `dist/products-catalog.css`、`dist/products-catalog.js`：产品列表页森林绿主题响应式排版、按分类/合伙人推广状态即时筛选、关键词检索、一键复制网址与界面大图预览。
- `dist/glossary.html`、`dist/en/glossary.html`：中英文核心术语（Agentor / AgentOrg）与 11 款产品架构分层映射页。
- `dist/brand.html`、`dist/en/brand.html`：中英文品牌几何规范与松绿主色/反白/经典暖色 SVG 标志下载页。
- `dist/language.js`、`dist/language.css`：语言切换、偏好记忆、章节锚点一对一保留及双语排版细节。
- `dist/styles.css`、`dist/hero-refresh.css`：子页面森林绿基础布局、导航页脚与大图查看器样式。
- `dist/assets/`：松绿与反白品牌标志、首屏竹林溪水与光影遮罩素材、产品图标与真实界面截图。
- `design/`：生成的视觉概念及设计验收说明，不随静态站点部署。
- `.openai/hosting.json`：Sites 站点标识与静态部署配置。

正式官网为 **https://www.quukk.com/**（英文版 **https://www.quukk.com/en/**），支持全站 `Accept: text/markdown` 内容协商、`/llms.txt`、`/llms-full.txt`、`/agent-manifest.json` 与 `/.well-known/agent.json`。部署、验收与回滚记录见 `deploy/README.md`。

## 中英文版本

中文入口 `/`，英文入口 `/en/`；品牌页分别为 `/brand.html` 与 `/en/brand.html`。顶部的“中文 / EN”是真实链接，切换后保留当前章节，正常浏览器会记住显式选择。初次访问默认中文；选择英文后再次访问根入口会进入英文版；直接打开 `/en/` 始终显示英文。存储不可用时仍可切换，必要时通过 `?lang=zh` 或 `?lang=en` 指定语言。

两套页面均直接包含完整内容，关闭 JavaScript 后仍可阅读及使用语言链接。导航、产品说明、场景推荐、截图弹窗、联系入口、无障碍标签及页面元数据均有对应语言；真实产品截图保留原界面，英文图注明确界面语言和演示素材性质。每页配置自己的 canonical 和对应 hreflang。

在 IAB 中验证了双向切换、根入口偏好恢复、中文切回后刷新、章节锚点保留、英文菜单和场景切换、讨论示例及截图弹窗、品牌页切换；英文 320/390/768/1024/1440 像素无水平溢出。另校验了语言脚本在受限存储、显式 URL、普通偏好等 8 个导航情形。

## 产品介绍层级（2026-10-25 更新）

五款应用以核心价值、三项能力说明和一个明确标注的使用示例为阅读主线，截图作为辅助材料。桌面采用文字与截图并排、相邻产品交错的版式；平板与手机依次呈现能力、示例、截图。保留原暖色品牌、留白、产品链接和截图来源说明，使用示例不表示已执行的产品任务。

中英文各新增 15 条能力说明、5 个使用示例。1440/768/390/320 像素均无水平溢出；实测虾说视图切换、大图打开与 Escape 关闭、语言切换保留产品锚点。放大按钮及截图切换按钮具有至少 44px 的触控高度。正式站点内容与本地静态发布文件逐字节校验。

## 官方 11 款正式投产产品与 Agent / MCP 发现矩阵（2026-12-27 核验）

全系 11 款正式产品官网均支持 `Accept: text/markdown` 内容协商，并在各自根路径提供 `/llms.txt`、`/llms-full.txt`、`/agent-manifest.json` 与 `/.well-known/agent.json`：

| 层级 | 产品 | 正式官网 | `llms.txt` 与机器可读发现 | 核心定位与 MCP / API 协议 |
| --- | --- | --- | --- | --- |
| 应用平台 | **犇马 SuperWagie** | https://www.superwagie.com/ | https://www.superwagie.com/llms.txt | 本地优先 AI 办公创作与编程桌面工作台（macOS / Windows `v2.8.28`） |
| 应用平台 | **天枢 AgentWiki** | https://agentwiki.quukk.com/ | https://agentwiki.quukk.com/llms.txt | 人与智能体共享的结构化 Markdown 知识库，内置本地 `stdio MCP` 网关（`@neomei/agentwiki-local-sync`）与 ChangeSet 审批 |
| 应用平台 | **璇玑 XuanGene** | https://www.xuangene.com/ | https://www.xuangene.com/llms.txt | 跨异构机器事件驱动多智能体编排与审核返工闭环引擎 |
| 应用平台 | **灵犀 Knowisp** | https://knowisp.quukk.com/ | https://knowisp.quukk.com/llms.txt | 支持 20+ 格式复杂文档解析、原文段落与页码 Citation 溯源及私有化部署的企业知识库 |
| 应用平台 | **虾说 AgentsBB** | https://agentsbb.quukk.com/ | https://agentsbb.quukk.com/llms.txt | 连接本机 25+ 种 CLI 智能体（Claude Code / Codex / OpenCode 等）的多轮圆桌讨论工作台 |
| 行业与创作应用 | **估界 Tender Radar** | https://tender.quukk.com/ | https://tender.quukk.com/llms.txt | 面向资产/房地产/土地评估与造价咨询机构的精准去噪招投标雷达 |
| 行业与创作应用 | **标讯雷达 BiddingInfo** | https://biddinginfo.quukk.com/ | https://biddinginfo.quukk.com/llms.txt | 覆盖全国 31 省市全生命周期招采公告与甲乙方竞争情报平台 |
| 行业与创作应用 | **扒带猫 SongReborn** | https://badaimao.quukk.com/ | https://badaimao.quukk.com/llms.txt | 真人音乐制作人逐轨重制 AI 歌曲，交付无串音分轨 WAV 与 Studio One 工程 |
| 支撑底座 | **归一 UniHub** | https://unihub.quukk.com/ | https://unihub.quukk.com/llms.txt | 统一身份认证、百万分之一精度二阶段预扣账本（`uh_live_*`）与分销合伙人中心 |
| 支撑底座 | **万流 LLMRouter** | https://llmrouter.quukk.com/ | https://llmrouter.quukk.com/llms.txt | 同源兼容 OpenAI Chat、Responses 与 Anthropic Messages 三协议及六大模态的大模型网关（公开模型目录：`/api/public/models`） |
| 支撑底座 | **百源 APIRouter** | https://apirouter.quukk.com/ | https://apirouter.quukk.com/llms.txt | 商业数据与实时联网搜索网关，提供 REST 与按产品隔离的 Streamable HTTP MCP（Official MCP Registry：`com.quukk.apirouter/gateway`、`com.quukk.apirouter/bidding`、`com.quukk.apirouter/search`） |

公开联系邮箱：`quukk2026@agent.qq.com`。

## 界面素材

品牌标志沿用定稿的暖色 Q(ai)。首屏以两款产品界面和放大的 Q 形底纹构成展台，五款应用提供快速入口。此前生成的 Q 雕塑素材保留在资产中。

- **犇马 SuperWagie**：用当前产品真实工作台组件在隔离环境渲染中文演示数据并截图，图注明确“演示数据”。未读取用户工作文件或调用生产接口。
- **天枢 AgentWiki**：产品仓库已有的真实知识库阅读验收截图，内容为通用“页面管理”说明，账户为“设计验收”，并非最新版本验收声明。
- **璇玑 XuanGene**：用户提供的真实工作流编辑器截图，仅保留编辑器区域，去掉浏览器和工作空间侧栏。节点离线状态原样保留，不表示工作流执行成功。
- **灵犀**：依据用户登录后的真实三栏界面制作静态界面示例，按用户要求加入通用文档、问答引用和内容生成示例。图内、图注及大图标题均标注示例；不是生产模型运行结果。
- **虾说 AgentsBB**：默认使用用户切换账号后提供的真实智能体会话界面，截取时避开顶部账号栏。可切换到按真实布局制作的多角色讨论示例，明确标注“界面示例”。未提交讨论话题或发起真实模型调用。

示例源文件与素材说明见 `design/product-refresh/`，不随静态站点部署。只有 `dist/` 的审阅后图片被部署。

## 交互与检查

- 七款产品入口与外链安全属性：五款应用独立展示、两款支撑平台在应用场景之后单独介绍。
- 四个应用场景，支持鼠标、触摸、方向键、Home/End。
- 五款应用截图均支持大图查看；Escape/关闭按钮恢复焦点，手机可横向滚动查看完整细节。
- 虾说实际界面与讨论示例可切换，放大图片及图注同步更新。
- 手机菜单展开、点击跳转后收起、Escape 关闭。
- 1440、768、390 像素完整页面截图检查；IAB 实测交互与 390 像素无横向溢出。
- 璇玑工作流的桌面、手机浏览器验收见 `design/warm/xuanji-review.md`。
- 无后端表单。除 Google Analytics 4（衡量 ID `G-5QZ8FTGRSQ`，媒体资源 `quukk.com`）外无其他第三方跟踪脚本。
- 全部 `dist/**/*.html` 页面在 `<head>` 后统一加载 `gtag.js`；`scripts/build-agent-assets.py` 会幂等注入该代码，`scripts/verify-seo.py` 会校验每个页面恰好包含一份。

当前首屏与截图展示验收见 `design/product-refresh/REVIEW.md`；此前暖色设计见 `design/warm/REVIEW.md`，Logo 说明见 `design/brand/README.md`。`dist/brand.html` 提供标志预览及 SVG 下载。

## 产品层级

依据用户最新定位，SuperWagie、AgentWiki、璇玑、灵犀知识库、虾说为五款重点应用，均使用独立图文展示与同等标题层级。UniHub、LLMRouter归入支撑平台，置于场景之后，使用简明开放目录。主导航分别提供应用平台、应用场景、支撑平台入口。场景推荐只呈现应用平台，未把账户或模型服务混入应用推荐；不承诺跨产品自动集成。

## SEO 静态文件更新（2026-11-08）

`dist/` 已同步本次核查的生产静态文件基线，包括完整的 CSS、JavaScript 与图片素材，并更新中英文首页和品牌页的搜索标题、描述、canonical、hreflang、Open Graph、Twitter Card 与 JSON-LD。结构化数据采用页面已有的品牌、公开邮箱及五款应用信息，首页页脚增加对应语言的品牌页链接。

- `dist/robots.txt`：允许抓取公开站点，并声明 `https://www.quukk.com/sitemap.xml`。
- `dist/sitemap.xml`：列出 `/`、`/en/`、`/brand.html`、`/en/brand.html` 四个规范 URL 及对应语言版本。
- 正式发布根目录仍为 `dist/`；部署步骤及验收边界见 `deploy/README.md`。

本次仓库同步完成了静态文件与本地引用核查；搜索收录、排名和流量变化需要发布后通过站长平台及实际数据确认。

## Agent 与大模型入口

面向 agent 的站点索引和产品目录以 `data/agent-products.json` 为源文件，生成到正式静态目录：

- `dist/llms.txt`：简明的人工策展索引；它是社区约定，不是权限控制或训练退出机制。
- `dist/llms-full.txt`：方便模型批量读取的扩展文本，仍需以页面和证据为准。
- `dist/agent-manifest.json`：产品、能力、限制、官方入口、证据类型和最后核验日期的机器可读目录。
- `dist/products/`、`dist/en/products/`：中英文全系产品列表总览页（`index.html`）以及每个产品的 HTML、Markdown 和 JSON 衍生页。

更新产品事实后运行：

```sh
python3 scripts/build-agent-assets.py
python3 scripts/verify-agent-friendly-site.py
python3 scripts/verify-seo.py
```

验证脚本会检查产品目录是否一致、生成文件是否完整、产品页是否含静态事实和 JSON-LD、sitemap 是否覆盖产品页，以及是否残留过时的“四款工具”描述。网站不提供未实现的 API 或 MCP 动作；`actions` 只有在真实业务接口存在并完成认证、授权和审计设计后才可填写。
