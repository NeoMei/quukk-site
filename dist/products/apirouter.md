# 百源 APIRouter

面向第三方收费数据与工具 API 的统一转接、智能缓存与二阶段计量计费网关。

## 适用客群

接入招投标大数据、企业工商情报等第三方收费 API 的行业 SaaS 应用与企业后端研发团队

## 核心卖点

- 上游密钥零暴露托管：业务应用通过归一统一密钥安全代调三方数据接口，无需在客户端或各业务端分发原始凭证
- 业务级成功断言与退费保护：深度校验上游返回状态，上游超时或报错自动释放预扣额度，异步轮询任务仅在完成时计费一次
- 高并发合并与智能缓存：内置并发请求合并与规范化响应缓存，兼顾高频检索毫秒级响应与上游配额保护

## 能力

- 商业数据 API 统一转接 (`public_description`)
- 智能缓存与二阶段计量 (`public_description`)

## 边界

- 公开官网、接入文档与目录页介绍不等同于具体三方数据源的接口配额或生产计费验收承诺；运营控制台（/operator-console）独立面向平台超管开放。

- **官方产品入口**: https://apirouter.quukk.com/
- **品牌与标志规范**: https://apirouter.quukk.com/brand/
- **运行形态**: Web
- **合伙人推广支持**: 产品官网直达
- **返回全系产品列表**: https://www.quukk.com/products/
- **访问方式**: external_site
- **证据状态**: public_description
- **最后核验**: 2026-12-12
- **公开动作**: 当前未声明公开动作。

## Evidence / 证据

- `public_site_copy`: https://apirouter.quukk.com/ — 百源 APIRouter 正式产品官网与 14 个在线商业数据路由目录。
- `public_site_copy`: https://apirouter.quukk.com/docs/ — 百源 APIRouter 开发接入文档（鉴权协议、缓存控制与错误码速查）。
- `public_site_copy`: https://apirouter.quukk.com/brand/ — 百源 APIRouter 品牌与标志规范页（含几何拆解与全套 SVG 矢量下载）。

本页记录公开介绍及证据边界，不是生产环境验收报告。
