# APIRouter

> Unified proxy, smart burst caching and two-phase metered settlement gateway for third-party commercial data APIs.

A unified proxy, smart caching and two-phase metered billing gateway for third-party commercial data and tool APIs.

## Quick Facts

- **Official product URL**: https://apirouter.quukk.com/
- **Role in AgentOrg**: Commercial data & tool API billing gateway
- **Platform**: Web
- **Partner promotion**: Direct product access
- **Brand & mark guide**: https://apirouter.quukk.com/en/brand/
- **Full product catalog**: https://www.quukk.com/en/products/
- **Access**: external_site
- **Evidence status**: public_description
- **Last verified**: 2026-12-23
- **Public actions**: None declared.

## How it collaborates in an AgentOrg

Acts as the secure proxy and metering gateway for external commercial data and tool APIs in an AgentOrg: powering procurement lookups from SuperWagie agents as well as live feeds behind Tender Radar and BiddingInfo with zero raw-key exposure.

## When to choose & product comparison

Choose APIRouter to proxy, cache and meter paid third-party commercial data or tool APIs with automatic hold release on upstream errors. Use LLMRouter for foundation model inference.

## Target audience

Vertical SaaS applications and backend teams integrating paid commercial data feeds such as tender and corporate APIs

## Key selling points

- Zero raw-key exposure: proxy commercial data APIs through unified UniHub credentials instead of raw vendor keys
- Business-status assertion & hold release: auto-release credit holds on upstream errors and bill polling tasks once
- Singleflight & smart response cache: deduplicate concurrent lookups to cut latency and protect upstream quotas

## Capabilities

- Commercial data API routing (`public_description`)
- Smart caching and two-phase metering (`public_description`)

## Frequently Asked Questions

### How does APIRouter's two-phase billing and refund protection work?

APIRouter places a credit hold before calling upstream vendors and inspects business-level response status: upstream timeouts or errors automatically release the hold, and async polling jobs are billed only once upon completion.

### How does APIRouter reduce latency and protect upstream API quotas?

Built-in singleflight request coalescing and normalized response caching deduplicate concurrent lookups so identical bursts hit upstream feeds only once.

### Where can developers find APIRouter integration docs?

Browse live data routes at https://apirouter.quukk.com/ and full authentication, cache-control and error-code documentation at https://apirouter.quukk.com/docs/.

## Limits & boundaries

- 公开官网、接入文档与目录页介绍不等同于具体三方数据源的接口配额或生产计费验收承诺；运营控制台（/operator-console）独立面向平台超管开放。

## Evidence / 证据

- `public_site_copy`: https://apirouter.quukk.com/ — Official Baiyuan APIRouter product homepage and 14-route commercial data catalog.
- `public_site_copy`: https://apirouter.quukk.com/docs/ — Baiyuan APIRouter developer documentation and integration reference.
- `public_site_copy`: https://apirouter.quukk.com/brand/ — Baiyuan APIRouter official brand & mark design guide and SVG downloads.

This page records public descriptions and evidence boundaries; it is not a production acceptance report.
