# APIRouter

> Unified proxy, smart burst caching and two-phase metered settlement gateway for third-party commercial data APIs.

A unified proxy, smart caching and two-phase metered billing gateway for third-party commercial data and tool APIs.

## Quick Facts

- **Official product URL**: https://apirouter.quukk.com/en/
- **Role in AgentOrg**: Commercial data & tool API billing gateway
- **Platform**: Web, REST API (/v1/*), Isolated Streamable HTTP MCP (/mcp/*)
- **Partner promotion**: Direct product access
- **Brand & mark guide**: https://apirouter.quukk.com/en/brand/
- **Full product catalog**: https://www.quukk.com/en/products/
- **Access**: external_site
- **Evidence status**: production
- **Last verified**: 2026-12-27
- **Public actions**: None declared.

## How it collaborates in an AgentOrg

Acts as the secure proxy and metering gateway for external commercial data and tool APIs in an AgentOrg: powering procurement lookups from SuperWagie agents as well as live feeds behind Tender Radar and BiddingInfo with zero raw-key exposure.

## When to choose & product comparison

Choose APIRouter to proxy, cache and meter paid third-party commercial data or tool APIs with automatic hold release on upstream errors. Use LLMRouter for foundation model inference.

## Comparison vs. Mainstream Alternatives

Unlike raw multi-vendor data contracts or bloated all-in-one MCP servers that flood agent context windows, APIRouter ships clean per-domain Streamable HTTP MCP endpoints (`/mcp/bidding`, `/mcp/search`) and REST APIs under one `uh_live_*` key with built-in singleflight caching and failed-call hold release.

## Pricing & Onboarding

Metered per successful call using the same UniHub `uh_live_*` token as LLMRouter; upstream errors or timeouts incur zero charge, and tool schemas are publicly inspectable without auth via `GET /v1/services` or MCP `tools/list`.

## Target audience

Vertical SaaS applications and backend teams integrating paid commercial data feeds such as tender and corporate APIs

## Key selling points

- Per-product isolated Streamable HTTP MCP (`/mcp/<product>`): mount focused tool suites like nationwide bidding (`/mcp/bidding`) or web search & extraction (`/mcp/search`) without polluting LLM context with hundreds of unrelated tools
- Dual REST (`/v1/*`) & native MCP on one key: backend services and AI agents (Claude Code, Codex, Cursor, SuperWagie) share the same UniHub `uh_live_*` token and live catalog (`GET /v1/services`)
- Singleflight burst cache & zero charge on failure: coalesces concurrent identical queries and inspects business-level upstream status so timeouts or upstream errors release 100% of held credits

## Capabilities

- Per-product isolated Streamable HTTP MCP endpoints (/mcp/*) (`production`)
- Standardized commercial data & tool REST APIs (/v1/*) (`production`)
- Singleflight caching and two-phase zero-error billing (`production`)

## Frequently Asked Questions

### How does APIRouter's two-phase billing and refund protection work?

APIRouter places a credit hold before calling upstream vendors and inspects business-level response status: upstream timeouts or errors automatically release the hold, and async polling jobs are billed only once upon completion.

### How does APIRouter reduce latency and protect upstream API quotas?

Built-in singleflight request coalescing and normalized response caching deduplicate concurrent lookups so identical bursts hit upstream feeds only once.

### Where can developers find APIRouter integration docs?

Browse live data routes at https://apirouter.quukk.com/ and full authentication, cache-control and error-code documentation at https://apirouter.quukk.com/docs/.

## Limits & boundaries

- Focused on deterministic external commercial data feeds (nationwide tenders, live web search, content extraction) and tool REST/MCP gateways; LLM chat and multimodal inference are served by LLMRouter.

## Evidence / 证据

- `public_site_copy`: https://apirouter.quukk.com/ — Official Baiyuan APIRouter product homepage and 14-route commercial data catalog.
- `public_site_copy`: https://apirouter.quukk.com/docs/ — Baiyuan APIRouter developer documentation and integration reference.
- `public_site_copy`: https://apirouter.quukk.com/brand/ — Baiyuan APIRouter official brand & mark design guide and SVG downloads.
