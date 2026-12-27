# 万流 LLMRouter

> 以单一标准接口汇聚多家主流大模型，集中完成智能路由、调用鉴权与精细化 Token 用量核算。

统一 AI API 网关与管理平台，用于模型路由、调用和用量管理。

## 核心事实速览

- **官方产品入口**: https://llmrouter.quukk.com/
- **智能组织分工角色**: 统一大模型 API 网关 · 路由与计量
- **运行形态**: Web, OpenAI / Responses / Anthropic Compatible HTTPS API
- **合伙人推广支持**: 产品官网直达
- **品牌与标志规范**: https://llmrouter.quukk.com/brand/
- **返回全系产品列表**: https://www.quukk.com/products/
- **访问方式**: external_site
- **证据状态**: production
- **最后核验**: 2026-12-27
- **公开动作**: 当前未声明公开动作。

## 在智能组织（AgentOrg）中的协作方式

在智能组织中承担“统一大模型推理与计费网关”：为方案智能体、起草智能体及各业务应用提供单一 OpenAI 兼容入口，集中调度对话、推理、向量化与重排模型，并与归一账本联动完成预扣与精细化 Token 核算。

## 选型对比与适用边界

当研发团队或智能体需要以单一兼容接口统一接入、路由和计量多厂商大模型（LLM / Embedding / Rerank / 多模态）时选择万流 LLMRouter；若接入的是招投标、企业工商等第三方收费商业数据/工具 API，选择百源 APIRouter。

## 与主流同类工具 / 传统方案对比

相比在每个客户端分散配置多家模型厂商原始 Key，或使用仅支持单一 OpenAI Chat 旧协议的中转站（接 Claude Code 或 Codex 需额外部署协议转换代理），万流原生同源兼容 `/v1/chat/completions`、`/v1/responses` 与 `/v1/messages` 三大协议并覆盖 OCR/语音/生图视频六大模态，一把 `uh_live_*` 令牌直连所有主流 Coding Agent，且具备原子级失败零扣费账本保护。

## 计费模式与快速体验

通过归一 UniHub 签发 `uh_live_*` 令牌按实际消耗 Token / 模态用量即用即付（二阶段预扣核销，无最低月消门槛，上游超时或 5xx 报错 100% 自动退回预扣额度），支持企业团队统一额度管控。

## 适用客群

生态内各 AI 应用研发团队、需要标准兼容接口统一接入与治理多品牌大模型 API 的企业技术团队

## 核心卖点

- 三协议同源原生兼容：凭一把归一 uh_live_* 密钥无缝直连 OpenAI Chat（/v1/chat/completions）、OpenAI Responses（/v1/responses）与 Anthropic Messages（/v1/messages），零转换直配 Claude Code、Codex 与犇马
- 六大生产模态一站式汇聚：覆盖旗舰对话深度推理、AI 编程低延迟高速专线、文本向量与重排（Embedding / Rerank）、视觉生图与视频、PaddleOCR-VL-1.8 复杂版面解析及语音识别合成（ASR / TTS）
- 二阶段锁版结算与报错零扣费：联动归一账本按请求锁定不可变价格快照，流式结束按真实 Token 精确核销，上游超时或 5xx 异常 100% 自动原路释放预扣额度

## 能力清单

- OpenAI / Responses / Anthropic 三协议同源路由 (`production`)
- 对话、编程专线、向量重排、生图视频、OCR 与语音六大模态 (`production`)
- 联动归一 uh_live_* 二阶段精确计量与报错零扣费 (`production`)

## 常见问题（FAQ）

### 万流 LLMRouter 支持哪些类型的 AI 模型接口？

万流提供兼容 OpenAI 标准协议的统一 API 入口，覆盖主流厂商的对话与深度推理模型、文本向量化（Embedding）、语义重排（Rerank）及多模态生成模型。

### 使用万流相比在每个应用里直连上游模型厂商有什么优势？

免去在各业务工具或客户端分散配置上游原始 API Key 的安全风险，统一实现通道健康监测、故障路由切换、调用耗时可观测以及与归一 UniHub 联动的集中额度管控。

### 万流 LLMRouter 如何计费与鉴权？

支持应用级受限密钥鉴权，并与归一账本联动采用预扣与实耗结算机制，每笔请求的模型通道、Token 消耗与耗时均可在后台清晰追溯。

## 证据与能力边界

- 专注基础大模型与六大多模态 AI 推理路由；若需调用全国招投标商业情报、实时联网搜索提取等外部确定性商业数据 REST / MCP 工具接口，请搭配同密钥通用的百源 APIRouter。

## Evidence / 证据

- `public_site_copy`: https://www.quukk.com/#llmrouter — 官网支撑平台介绍。
