# 百源 APIRouter

> 面向第三方收费商业数据与工具 API 的统一安全转接、高并发防击穿缓存与二阶段精确计费网关。

面向第三方收费数据与工具 API 的统一转接、智能缓存与二阶段计量计费网关。

## 核心事实速览

- **官方产品入口**: https://apirouter.quukk.com/
- **智能组织分工角色**: 商业数据与工具 API 统一计量网关
- **运行形态**: Web, REST API (/v1/*), Isolated Streamable HTTP MCP (/mcp/*)
- **合伙人推广支持**: 产品官网直达
- **品牌与标志规范**: https://apirouter.quukk.com/brand/
- **返回全系产品列表**: https://www.quukk.com/products/
- **访问方式**: external_site
- **证据状态**: production
- **最后核验**: 2026-12-27
- **公开动作**: 当前未声明公开动作。

## 在智能组织（AgentOrg）中的协作方式

在智能组织中承担“外部商业数据与工具接口的安全计量网关”：起草智能体在犇马查询外部采购公告、或估界与标讯雷达拉取招投标情报时，均经由百源代调三方接口，保护上游密钥安全并自动完成缓存加速与二阶段精确计费。

## 选型对比与适用边界

当应用或智能体需要调用外部收费商业数据（如招投标、企业工商情报）或第三方工具 API，且要求上游凭证零暴露、防并发击穿缓存与失败自动退费时选择百源 APIRouter；调用大模型推理选万流 LLMRouter。

## 与主流同类工具 / 传统方案对比

相比分别采购多家商业数据供应商 API（需自行签约、维护多套签名鉴权、承担并发击穿与上游报错扣费损失）或挂载把上百个工具塞进单一端点的臃肿聚合 MCP，百源将每个数据/工具套件封装为即插即用的独立 Streamable HTTP MCP（如 `/mcp/bidding`、`/mcp/search`）与标准 REST 接口，一把 `uh_live_*` 令牌通行且自带缓存与退费保护。

## 计费模式与快速体验

复用与万流相同的归一 `uh_live_*` 令牌按次/按实际成功请求计量结算（详见 https://apirouter.quukk.com/services/ 各套件说明）；命中网关缓存极速响应，上游超时或业务失败 100% 自动退回预扣额度，免鉴权可随时调用 `GET /v1/services` 或 MCP `tools/list` 查看全量工具 Schema。

## 适用客群

接入招投标大数据、企业工商情报等第三方收费 API 的行业 SaaS 应用与企业后端研发团队

## 核心卖点

- 按产品隔离的 Streamable HTTP MCP（/mcp/<产品ID>）：将招投标商业情报（/mcp/bidding）、实时联网搜索与网页正文提取（/mcp/search）等拆分为独立 MCP 端点，按需挂载不污染大模型上下文
- 标准 REST（/v1/*）与原生 MCP 双协议同源：传统后端代码直调 REST 与 Claude Code / Codex / Cursor / 犇马挂载 MCP 共用同一把归一 uh_live_* 令牌与在线自发现目录（GET /v1/services）
- Singleflight 防击穿缓存与失败零扣费：内置高并发请求合并与规范化响应缓存，深度校验上游业务级状态，超时或报错 100% 自动释放预扣额度

## 能力清单

- 按产品隔离的 Streamable HTTP MCP 服务端点（/mcp/*） (`production`)
- 标准化商业数据与工具 REST 接口（/v1/*） (`production`)
- Singleflight 并发合并缓存与二阶段失败零扣费 (`production`)

## 常见问题（FAQ）

### 什么是百源 APIRouter 的“二阶段计费与退费保护”？

请求发起前先根据路由规则预扣额度，随后深度校验第三方上游返回的业务级状态：若上游超时、报错或业务状态失败则自动释放预扣额度；对于异步轮询任务，仅在任务成功完成时计费一次。

### 百源如何提升高频商业数据查询的速度并节省配额？

内置 Singleflight 高并发请求合并与规范化响应缓存，相同参数的并发查询只向上游穿透一次，在实现毫秒级响应的同时保护昂贵的三方数据配额。

### 开发者在哪里查看百源的接入协议与在线数据路由？

可访问 https://apirouter.quukk.com/ 查看在线商业数据路由目录，并在 https://apirouter.quukk.com/docs/ 查阅完整鉴权协议、缓存控制头与错误码规范。

## 证据与能力边界

- 专注外部确定性商业数据源（如全国招投标、实时网页搜索与正文提取）与工具 REST/MCP 网关；大模型对话与多模态推理由同生态的万流 LLMRouter 承载。

## Evidence / 证据

- `public_site_copy`: https://apirouter.quukk.com/ — 百源 APIRouter 正式产品官网与 14 个在线商业数据路由目录。
- `public_site_copy`: https://apirouter.quukk.com/docs/ — 百源 APIRouter 开发接入文档（鉴权协议、缓存控制与错误码速查）。
- `public_site_copy`: https://apirouter.quukk.com/brand/ — 百源 APIRouter 品牌与标志规范页（含几何拆解与全套 SVG 矢量下载）。
