# LLMRouter

> Aggregate mainstream foundation models behind one OpenAI-compatible gateway with unified routing and token metering.

A unified AI API gateway and management platform for model routing, calls and usage management.

## Quick Facts

- **Official product URL**: https://llmrouter.quukk.com/en/
- **Role in AgentOrg**: Unified LLM API gateway · Routing & metering
- **Platform**: Web, OpenAI / Responses / Anthropic Compatible HTTPS API
- **Partner promotion**: Direct product access
- **Brand & mark guide**: https://llmrouter.quukk.com/en/brand/
- **Full product catalog**: https://www.quukk.com/en/products/
- **Access**: external_site
- **Evidence status**: production
- **Last verified**: 2026-12-27
- **Public actions**: None declared.

## How it collaborates in an AgentOrg

Provides the unified foundation-model routing and token metering gateway for an AgentOrg: giving agents and apps a single OpenAI-compatible endpoint across chat, reasoning, embedding, rerank and multimodal models with two-phase UniHub credit settlement.

## When to choose & product comparison

Choose LLMRouter for unified OpenAI-compatible foundation model routing and token metering. Choose APIRouter when proxying and metering third-party commercial data or external tool APIs.

## Comparison vs. Mainstream Alternatives

Unlike single-protocol relays that require local translation proxies for Claude Code (`/v1/messages`) or OpenAI Codex (`/v1/responses`), LLMRouter natively serves all three protocols plus 6 multimodal endpoints (including PaddleOCR-VL-1.8) under one `uh_live_*` token with atomic error-refund guarantees.

## Pricing & Onboarding

Pay-as-you-go per actual token/modality usage with a UniHub `uh_live_*` token—two-phase reserve/settle billing with no monthly minimum, enterprise quota caps, and 100% automatic hold release on upstream errors.

## Target audience

AI product engineering teams and enterprise developers standardizing multi-vendor LLM API routing and cost control

## Key selling points

- Native tri-protocol gateway: one UniHub `uh_live_*` key speaks OpenAI Chat (`/v1/chat/completions`), OpenAI Responses (`/v1/responses`), and Anthropic Messages (`/v1/messages`) natively for Claude Code, Codex, and SDKs
- Six production modalities in one endpoint: flagship chat/reasoning, low-latency AI coding lane, Embeddings & Rerank, image/video generation, PaddleOCR-VL-1.8 layout OCR, and ASR/TTS speech
- Two-phase micro-credit settlement & zero error charge: locks immutable price snapshots per request and automatically releases 100% of held credits on upstream timeouts or 5xx errors

## Capabilities

- Native OpenAI Chat, Responses & Anthropic Messages routing (`production`)
- Six modalities including coding lane & PaddleOCR-VL-1.8 (`production`)
- Two-phase UniHub token settlement with zero charge on upstream errors (`production`)

## Frequently Asked Questions

### What model types does LLMRouter support?

LLMRouter exposes an OpenAI-compatible API covering mainstream chat, reasoning, text embedding, reranking and multimodal generation models.

### Why route through LLMRouter instead of embedding raw vendor API keys in every tool?

It eliminates scattered upstream secrets, centralizes channel health monitoring and failover routing, and unifies token usage observability and spending caps with UniHub.

### How are requests authenticated and metered?

Apps authenticate with scoped keys while LLMRouter coordinates two-phase credit holds and token-level settlement against UniHub accounts.

## Limits & boundaries

- Focused on foundation LLMs and six-modality AI inference routing; for deterministic external commercial data feeds such as nationwide tender intelligence and live web search/extraction REST or MCP tools, pair it with APIRouter (same API key).

## Evidence / 证据

- `public_site_copy`: https://www.quukk.com/#llmrouter — Official homepage support platform introduction.
