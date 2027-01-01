#!/usr/bin/env python3
"""Generate deterministic product catalog, SEO metadata, and GEO / agent discovery assets from data/agent-products.json."""
from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "agent-products.json"
DIST = ROOT / "dist"
SM_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML_NS = "http://www.w3.org/1999/xhtml"
ET.register_namespace("", SM_NS)
ET.register_namespace("xhtml", XHTML_NS)

VALID_CATEGORIES = ("application", "industry", "support")

PREVIEW_DIMENSIONS: dict[str, tuple[int, int, str]] = {
    "/assets/agentorg/superwagie-current.jpg": (1440, 900, "image/jpeg"),
    "/assets/agentorg/superwagie-current-en.jpg": (1440, 900, "image/jpeg"),
    "/assets/agentorg/workspace-zh.png": (2720, 1640, "image/png"),
    "/assets/agentorg/workspace-en.png": (2720, 1640, "image/png"),
    "/assets/agentorg/xuangene-xinfengxiang.jpg": (1920, 1080, "image/jpeg"),
    "/assets/agentorg/xuangene-chippulse-en.jpg": (1920, 1080, "image/jpeg"),
    "/assets/agentorg/ask.png": (2880, 1800, "image/png"),
    "/assets/agentorg/ask-en.png": (2880, 1800, "image/png"),
    "/assets/agentorg/quukk-og-1200x630.jpg": (1200, 630, "image/jpeg"),
    "/assets/agentorg/quukk-og-en-1200x630.jpg": (1200, 630, "image/jpeg"),
    "/assets/products/superwagie-workbench.jpg": (1440, 900, "image/jpeg"),
    "/assets/products/agentwiki-reading.png": (3380, 1866, "image/png"),
    "/assets/products/xuanji-workflow.jpg": (1440, 865, "image/jpeg"),
    "/assets/products/lingxi-knowledge-demo.jpg": (1280, 860, "image/jpeg"),
    "/assets/products/xiashuo-live.jpg": (1800, 1003, "image/jpeg"),
    "/assets/products/agentsbb-en.jpg": (1800, 1003, "image/jpeg"),
    "/assets/quukk-warm-sculpture.jpg": (1254, 1254, "image/jpeg"),
}

ROBOTS_CONTENT = "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"

GA_MEASUREMENT_ID = "G-5QZ8FTGRSQ"
GA_START_MARKER = "<!-- Google Analytics 4 -->"
GA_END_MARKER = "<!-- End Google Analytics 4 -->"
GA_SNIPPET = f'''{GA_START_MARKER}
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{GA_MEASUREMENT_ID}');
</script>
{GA_END_MARKER}'''


def inject_ga_snippet(content: str) -> str:
    """Idempotently insert the single site-wide GA4 gtag snippet right after <head>."""
    pattern = re.compile(
        rf"(?:\r?\n)?[ \t]*{re.escape(GA_START_MARKER)}.*?{re.escape(GA_END_MARKER)}[ \t]*(?:\r?\n)?",
        re.S,
    )
    content, removed = pattern.subn("", content)
    if removed > 1:
        raise ValueError("page contains duplicate GA4 snippets")
    if not removed and content.count(GA_MEASUREMENT_ID):
        raise ValueError("page contains an untagged GA measurement snippet; refusing to duplicate it")
    match = re.search(
        r"<head>(?:\s*<meta\b[^>]*\bcharset\s*=\s*['\"]?[^'\"\s>]+['\"]?[^>]*>)?",
        content,
        flags=re.I,
    )
    if not match:
        raise ValueError("HTML document is missing <head>")
    rest = content[match.end():]
    prefix = content[:match.end()]
    if rest.startswith("\r\n"):
        rest = rest[2:]
        return prefix + "\r\n" + GA_SNIPPET + "\r\n" + rest
    if rest.startswith("\n"):
        rest = rest[1:]
        return prefix + "\n" + GA_SNIPPET + "\n" + rest
    return prefix + "\n" + GA_SNIPPET + "\n" + rest


def load_source() -> dict[str, Any]:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    if data.get("schema_version") != "1":
        raise ValueError("unsupported schema_version")
    if not isinstance(data.get("products"), list) or not data["products"]:
        raise ValueError("products must be a non-empty list")
    ids: set[str] = set()
    required = {
        "id", "category", "name_zh", "name_en", "url", "display_domain",
        "operating_system", "seo_headline_zh", "seo_headline_en",
        "partner_supported", "logo_kind", "logo_src", "role_zh", "role_en",
        "tagline_zh", "tagline_en", "audience_zh", "audience_en",
        "highlights_zh", "highlights_en", "description_zh", "description_en",
        "capabilities", "limits", "status", "last_verified", "evidence", "actions",
    }
    for product in data["products"]:
        missing = required - set(product)
        if missing:
            raise ValueError(f"{product.get('id', '<unknown>')} missing {sorted(missing)}")
        if product["category"] not in VALID_CATEGORIES:
            raise ValueError(f"{product['id']} has unsupported category {product['category']!r}")
        if product["id"] in ids:
            raise ValueError(f"duplicate product id: {product['id']}")
        ids.add(product["id"])
        if product["actions"]:
            raise ValueError(
                f"{product['id']} exposes actions; add only a real public action with a reviewed contract"
            )
    return data


def catalog_url(language: str) -> str:
    return "https://www.quukk.com/en/products/" if language == "en" else "https://www.quukk.com/products/"


def detail_url(product: dict[str, Any], language: str) -> str:
    return f"{catalog_url(language)}{product['id']}.html"


def localized_product_url(product: dict[str, Any], is_english: bool) -> str:
    if not is_english:
        return product["url"]
    if product.get("url_en"):
        return product["url_en"]
    if product["id"] == "xuanji":
        return "https://www.xuangene.com/product/en"
    return product["url"].rstrip("/") + "/en/"


def app_category_schema(category: str) -> str:
    if category == "application":
        return "AI application"
    if category == "industry":
        return "BusinessApplication"
    return "DeveloperApplication"


def category_label(category: str, is_english: bool) -> str:
    if category == "application":
        return "Featured AI App" if is_english else "重点 AI 应用"
    if category == "industry":
        return "Industry & Creative App" if is_english else "行业与创作应用"
    return "Core Infrastructure" if is_english else "支撑底座"


def localized_preview_image(product: dict[str, Any] | None, is_english: bool) -> str | None:
    if not product:
        return None
    if is_english and product.get("preview_image_en"):
        return product["preview_image_en"]
    return product.get("preview_image")


def resolve_og_image(product: dict[str, Any] | None, is_english: bool) -> dict[str, Any]:
    default_og = "/assets/agentorg/quukk-og-en-1200x630.jpg" if is_english else "/assets/agentorg/quukk-og-1200x630.jpg"
    preview_rel = localized_preview_image(product, is_english)
    rel = preview_rel or default_og
    width, height, mime = PREVIEW_DIMENSIONS.get(rel, (1200, 630, "image/jpeg"))
    if preview_rel:
        name = product["name_en"] if is_english else product["name_zh"]
        alt = (
            product.get("preview_caption_en")
            if is_english and product.get("preview_caption_en")
            else product.get("preview_caption_zh")
            if not is_english and product.get("preview_caption_zh")
            else (f"{name} product interface preview" if is_english else f"{name} 产品界面预览")
        )
    else:
        alt = (
            "quukk AgentOrg — Put AI to work across teams of AI agents"
            if is_english
            else "quukk 智能组织（AgentOrg）· 让智能，成为生产力"
        )
    return {
        "url": f"https://www.quukk.com{rel}",
        "rel": rel,
        "width": width,
        "height": height,
        "mime": mime,
        "alt": alt,
    }


def rich_organization_node(latest: str, data: dict[str, Any], is_english: bool = False) -> dict[str, Any]:
    site = data["site"]
    same_as = sorted({p["url"] for p in data["products"] if p.get("url")})
    return {
        "@type": "Organization",
        "@id": "https://www.quukk.com/#organization",
        "name": "quukk",
        "alternateName": ["quukk AgentOrg", "quukk 智能组织"],
        "url": "https://www.quukk.com/",
        "description": site["description_en"] if is_english else site["description_zh"],
        "logo": {
            "@type": "ImageObject",
            "url": "https://www.quukk.com/assets/brand/quukk-symbol-ai-pine.svg",
            "width": 224,
            "height": 224,
        },
        "image": (
            "https://www.quukk.com/assets/agentorg/quukk-og-en-1200x630.jpg"
            if is_english
            else "https://www.quukk.com/assets/agentorg/quukk-og-1200x630.jpg"
        ),
        "email": site["contact"],
        "contactPoint": [
            {
                "@type": "ContactPoint",
                "email": site["contact"],
                "contactType": "customer support",
                "availableLanguage": ["zh-CN", "en"],
            }
        ],
        "knowsAbout": [
            "AgentOrg",
            "智能组织",
            "Agentor",
            "智人",
            "Multi-Agent Collaboration",
            "多智能体协作",
            "Enterprise Knowledge Base",
            "Multi-Agent Workflow Orchestration",
            "LLM API Gateway",
            "Tender & Procurement Intelligence",
        ],
        "sameAs": same_as,
        "dateModified": latest,
    }


def base_org_and_site_graph(latest: str, data: dict[str, Any], is_english: bool = False) -> list[dict[str, Any]]:
    return [
        rich_organization_node(latest, data, is_english=is_english),
        {
            "@type": "WebSite",
            "@id": "https://www.quukk.com/#website",
            "name": "quukk",
            "alternateName": "AgentOrg by quukk" if is_english else "quukk · 让智能，成为生产力",
            "url": "https://www.quukk.com/",
            "inLanguage": ["zh-CN", "en"],
            "publisher": {"@id": "https://www.quukk.com/#organization"},
            "dateModified": latest,
        },
    ]


def software_entity(product: dict[str, Any], language: str, website_id: str = "https://www.quukk.com/#website") -> dict[str, Any]:
    is_english = language == "en"
    page = detail_url(product, language)
    og_img = resolve_og_image(product, is_english)
    node: dict[str, Any] = {
        "@type": "SoftwareApplication",
        "@id": f"{page}#software",
        "name": product["name_en"] if is_english else product["name_zh"],
        "alternateName": product.get("aliases", []),
        "description": product["tagline_en"] if is_english else product["tagline_zh"],
        "url": page,
        "sameAs": localized_product_url(product, is_english),
        "applicationCategory": app_category_schema(product["category"]),
        "operatingSystem": product["operating_system"],
        "inLanguage": ["zh-CN", "en"],
        "image": og_img["url"],
        "audience": {
            "@type": "BusinessAudience",
            "audienceType": product["audience_en"] if is_english else product["audience_zh"],
        },
        "featureList": [item["name_en"] if is_english else item["name_zh"] for item in product["capabilities"]],
        "publisher": {"@id": "https://www.quukk.com/#organization"},
        "dateModified": product["last_verified"],
        "isPartOf": {"@id": website_id},
    }
    if product.get("software_version"):
        node["softwareVersion"] = product["software_version"]
    return node


def split_highlight(item: str) -> tuple[str, str]:
    for sep in ("：", ": "):
        if sep in item:
            head, tail = item.split(sep, 1)
            return head.strip(), tail.strip()
    return "", item.strip()


def manifest(data: dict[str, Any]) -> dict[str, Any]:
    site = data["site"]
    products: list[dict[str, Any]] = []
    for product in data["products"]:
        products.append(
            {
                "id": product["id"],
                "category": product["category"],
                "name": {"zh-CN": product["name_zh"], "en": product["name_en"]},
                "aliases": product.get("aliases", []),
                "url": product["url"],
                "url_en": localized_product_url(product, True),
                "display_domain": product["display_domain"],
                **({"brand_pages": product["brand_pages"]} if product.get("brand_pages") else {}),
                "operating_system": product["operating_system"],
                "partner_supported": bool(product["partner_supported"]),
                "role": {"zh-CN": product["role_zh"], "en": product["role_en"]},
                "tagline": {"zh-CN": product["tagline_zh"], "en": product["tagline_en"]},
                "audience": {"zh-CN": product["audience_zh"], "en": product["audience_en"]},
                "highlights": {"zh-CN": product["highlights_zh"], "en": product["highlights_en"]},
                "agentorg_collaboration": {
                    "zh-CN": product.get("agentorg_collaboration_zh", ""),
                    "en": product.get("agentorg_collaboration_en", ""),
                },
                "selection_note": {
                    "zh-CN": product.get("selection_note_zh", ""),
                    "en": product.get("selection_note_en", ""),
                },
                "external_comparison": {
                    "zh-CN": product.get("external_comparison_zh", ""),
                    "en": product.get("external_comparison_en", ""),
                },
                "pricing": {
                    "zh-CN": product.get("pricing_zh", ""),
                    "en": product.get("pricing_en", ""),
                },
                **({"software_version": product["software_version"]} if product.get("software_version") else {}),
                "faqs": {
                    "zh-CN": [{"question": q, "answer": a} for q, a in product.get("faqs_zh", [])],
                    "en": [{"question": q, "answer": a} for q, a in product.get("faqs_en", [])],
                },
                "detail_pages": {"zh-CN": detail_url(product, "zh"), "en": detail_url(product, "en")},
                "machine_readable": {
                    "markdown_zh": detail_url(product, "zh")[:-5] + ".md",
                    "markdown_en": detail_url(product, "en")[:-5] + ".md",
                    "json_zh": detail_url(product, "zh")[:-5] + ".json",
                    "json_en": detail_url(product, "en")[:-5] + ".json",
                },
                "description": {"zh-CN": product["description_zh"], "en": product["description_en"]},
                "capabilities": product["capabilities"],
                "limits": product["limits"],
                "access": product.get("access", "external_site"),
                "actions": product["actions"],
                "status": product["status"],
                "last_verified": product["last_verified"],
                "evidence": product["evidence"],
            }
        )
    return {
        "schema_version": "1",
        "type": "agent-manifest",
        "last_updated": max(p["last_verified"] for p in data["products"]),
        "site": {
            "name": site["name"],
            "url": site["url"],
            "languages": site["languages"],
            "description": {"zh-CN": site["description_zh"], "en": site["description_en"]},
            "contact": site["contact"],
        },
        "concepts": data.get("concepts", []),
        "workflows": data.get("workflows", []),
        "disambiguation": data.get("disambiguation", []),
        "catalog": site["catalog"],
        "partner_portal": site["partner_portal"],
        "glossary": site["glossary"],
        "brand": site["brand"],
        "discovery": {
            "llms": "https://www.quukk.com/llms.txt",
            "llms_full": "https://www.quukk.com/llms-full.txt",
            "manifest": "https://www.quukk.com/agent-manifest.json",
            "agent_card": "https://www.quukk.com/.well-known/agent.json",
            "sitemap": "https://www.quukk.com/sitemap.xml",
            "markdown_home_zh": "https://www.quukk.com/index.md",
            "markdown_home_en": "https://www.quukk.com/en/index.md",
            "markdown_catalog_zh": "https://www.quukk.com/products/index.md",
            "markdown_catalog_en": "https://www.quukk.com/en/products/index.md",
            "products_zh": site["catalog"]["zh"],
            "products_en": site["catalog"]["en"],
            "content_negotiation": "Send Accept: text/markdown on any HTML URL to receive clean UTF-8 Markdown directly.",
            "mcp_gateway": "https://apirouter.quukk.com/mcp",
            "llm_gateway": "https://llmrouter.quukk.com/",
            "identity_oidc": "https://unihub.quukk.com/.well-known/openid-configuration",
        },
        "products": products,
    }


def concise_llms(data: dict[str, Any]) -> str:
    site = data["site"]
    total = len(data["products"])
    lines = [
        "# quukk — 智能组织（AgentOrg）与多智能体协作基础设施",
        "",
        f"> {site['description_zh']}",
        f"> English summary: {site['description_en']}",
        "",
        "## 核心术语定义 (Core Concepts)",
        "",
    ]
    for concept in data.get("concepts", []):
        lines.append(f"- **{concept['term_zh']} / {concept['term_en']}**: {concept['definition_zh']}")
    lines.extend(
        [
            "",
            "## 机器可读与权威入口 (Canonical & Machine-Readable Endpoints)",
            "",
            "- [中文官网首页](https://www.quukk.com/): 智能组织（AgentOrg）协作总图、门店试点跨角色交接示例、四大行业场景与核心应用预览。",
            "- [English Homepage](https://www.quukk.com/en/): AgentOrg architecture, 5 core AI applications, use cases and core infrastructure.",
            f"- [全系产品与推广目录（中文，共 {total} 款）]({site['catalog']['zh']}): 全系产品定位、对比矩阵、适用客群、官网直达与归一合伙人推广指南。",
            f"- [Full Product & Partner Catalog (English, {total} products)]({site['catalog']['en']}): Side-by-side comparison matrix, target customers and direct product links.",
            "- [术语与架构映射表（中文）](https://www.quukk.com/glossary.html): 智人（Agentor）与智能组织（AgentOrg）定义及产品分工映射。",
            "- [Glossary & Architecture Mapping (English)](https://www.quukk.com/en/glossary.html): Definitions of Agentor and AgentOrg mapped to the product suite.",
            "- [agent-manifest.json](https://www.quukk.com/agent-manifest.json): 结构化 JSON 目录（含概念、协作流、选型对比、能力、边界、证据与核验时间）。",
            "- [llms-full.txt](https://www.quukk.com/llms-full.txt): 中英双语完整知识导出文本（含全部产品 FAQ 与跨产品工作流）。",
            "- [品牌与 SVG 标志规范](https://www.quukk.com/brand.html): quukk 品牌几何构造与矢量标志下载。",
            "",
        ]
    )
    sections = (
        ("application", "## 01 · 重点 AI 生产力与协作应用 (Core AI Productivity & Collaboration Apps)"),
        ("industry", "## 02 · 行业商机与创作垂直应用 (Vertical Industry & Creative Apps)"),
        ("support", "## 03 · 统一身份与网关支撑底座 (Unified Identity & API Gateway Infrastructure)"),
    )
    for category, heading in sections:
        lines.extend([heading, ""])
        for product in data["products"]:
            if product["category"] == category:
                partner_tag = "（支持归一合伙人推广）" if product["partner_supported"] else "（官网直达）"
                pricing_brief = f" 计费/体验：{product['pricing_zh']}" if product.get("pricing_zh") else ""
                vs_brief = f" 对比优势：{product['external_comparison_zh']}" if product.get("external_comparison_zh") else ""
                lines.append(
                    f"- [{product['name_zh']}]({product['url']}){partner_tag}: {product['tagline_zh']}"
                    f" 适用客群：{product['audience_zh']}。{pricing_brief}{vs_brief}"
                    f" [中文说明](https://www.quukk.com/products/{product['id']}.html)"
                    f" | [English](https://www.quukk.com/en/products/{product['id']}.html)"
                    f" | [Markdown](https://www.quukk.com/products/{product['id']}.md)"
                    f" | [JSON](https://www.quukk.com/products/{product['id']}.json)"
                )
        lines.append("")

    if data.get("disambiguation"):
        lines.extend(["## 产品选型与相邻产品区别 (Product Disambiguation Guide)", ""])
        for item in data["disambiguation"]:
            lines.append(f"- **{item['question_zh']}** {item['answer_zh']}")
        lines.append("")

    if data.get("workflows"):
        lines.extend(["## 跨产品多智能体协作示例 (Multi-Agent Collaboration Workflows)", ""])
        for wf in data["workflows"]:
            lines.append(f"- **{wf['name_zh']} ({wf['name_en']})**: {wf['summary_zh']}")
        lines.append("")

    lines.extend(
        [
            "## 接入、鉴权与商务说明 (Onboarding, Gateways & Contact)",
            "",
            f"- 全部 {total} 款产品均处于正式生产运行状态（status: `production`），支持请求头 `Accept: text/markdown` 直接获取任意页面的纯净 Markdown 正文。",
            "- 统一身份与 API 令牌：在 https://unihub.quukk.com/ 免费注册即可通行已接入应用，并签发 `uh_live_*` 令牌同时调用万流大模型网关（https://llmrouter.quukk.com/）与百源商业数据/隔离式 MCP 网关（https://apirouter.quukk.com/mcp）。",
            f"- 商务与私有化部署咨询：{site['contact']}；渠道分销合伙人中心：{site['partner_portal']['landing']}。",
            "",
        ]
    )
    return "\n".join(lines)


def full_llms(data: dict[str, Any]) -> str:
    site = data["site"]
    latest = max(p["last_verified"] for p in data["products"])
    lines = [
        "# quukk — Full Bilingual Machine-Readable Knowledge Export (llms-full.txt)",
        "",
        "> Curated bilingual (zh-CN & English) reference for search engines, generative answer engines (GEO) and AI agents. It reflects verified public product facts and explicit evidence boundaries; it does not grant access to private data.",
        "",
        "## 1. Organization & Canonical Entry Points",
        "",
        f"- Organization: {site['name']}",
        f"- Canonical Homepage (zh-CN): {site['url']}",
        "- Canonical Homepage (en): https://www.quukk.com/en/",
        f"- Product & Partner Catalog (zh-CN): {site['catalog']['zh']}",
        f"- Product & Partner Catalog (en): {site['catalog']['en']}",
        f"- Glossary & Architecture Mapping (zh-CN): {site['glossary']['zh']}",
        f"- Glossary & Architecture Mapping (en): {site['glossary']['en']}",
        f"- Brand & SVG Guidelines (zh-CN / en): {site['brand']['zh']} | {site['brand']['en']}",
        f"- UniHub Partner Center: {site['partner_portal']['landing']} (Console: {site['partner_portal']['console']})",
        f"- Official Contact Email: {site['contact']}",
        f"- Structured JSON Manifest: https://www.quukk.com/agent-manifest.json",
        f"- Last Verified: {latest}",
        f"- Summary (zh-CN): {site['description_zh']}",
        f"- Summary (en): {site['description_en']}",
        "",
        "## 2. Core Organizational Concepts (Agentor & AgentOrg)",
        "",
    ]
    for concept in data.get("concepts", []):
        lines.extend(
            [
                f"### {concept['term_zh']} / {concept['term_en']}",
                f"- Aliases: {', '.join(concept.get('aliases', []))}",
                f"- 中文定义: {concept['definition_zh']}",
                f"- English definition: {concept['definition_en']}",
                "",
            ]
        )

    if data.get("disambiguation"):
        lines.extend(["## 3. Product Selection & Disambiguation Matrix (高频选型对比)", ""])
        for item in data["disambiguation"]:
            lines.extend(
                [
                    f"### {item['question_zh']} / {item['question_en']}",
                    f"- 中文解答: {item['answer_zh']}",
                    f"- English answer: {item['answer_en']}",
                    "",
                ]
            )

    if data.get("workflows"):
        lines.extend(["## 4. Verified Multi-Product AgentOrg Workflows (跨产品协同场景)", ""])
        for wf in data["workflows"]:
            lines.extend(
                [
                    f"### {wf['name_zh']} / {wf['name_en']}",
                    f"- Participating products: {', '.join(wf['products'])}",
                    f"- 中文流程: {wf['summary_zh']}",
                    f"- English flow: {wf['summary_en']}",
                    "",
                ]
            )

    sections = (
        ("application", "5. Core AI Productivity & Collaboration Applications (重点 AI 应用)"),
        ("industry", "6. Vertical Industry & Creative Applications (行业与创作垂直应用)"),
        ("support", "7. Unified Identity, Model & Data API Infrastructure (支撑底座)"),
    )
    for category, heading in sections:
        lines.extend([f"## {heading}", ""])
        for product in data["products"]:
            if product["category"] != category:
                continue
            lines.extend(
                [
                    f"### {product['name_zh']} ({product['name_en']})",
                    "",
                    f"- ID: `{product['id']}`",
                    f"- Official URL (zh-CN): {product['url']}",
                    f"- Official URL (en): {localized_product_url(product, True)}",
                    f"- Aliases: {', '.join(product.get('aliases', []))}",
                    f"- Platform / OS: {product['operating_system']}",
                    f"- UniHub Partner Referral Supported: {'yes (https://unihub.quukk.com/partner)' if product['partner_supported'] else 'no (direct access)'}",
                    f"- Role in AgentOrg: {product['role_zh']} / {product['role_en']}",
                    f"- Detail Page (zh-CN): https://www.quukk.com/products/{product['id']}.html (Markdown: https://www.quukk.com/products/{product['id']}.md | JSON: https://www.quukk.com/products/{product['id']}.json)",
                    f"- Detail Page (en): https://www.quukk.com/en/products/{product['id']}.html (Markdown: https://www.quukk.com/en/products/{product['id']}.md | JSON: https://www.quukk.com/en/products/{product['id']}.json)",
                    *([f"- Brand Guide (zh / en): {product['brand_pages']['zh']} | {product['brand_pages']['en']}"] if product.get("brand_pages") else []),
                    f"- Tagline (zh-CN): {product['tagline_zh']}",
                    f"- Tagline (en): {product['tagline_en']}",
                    f"- Description (zh-CN): {product['description_zh']}",
                    f"- Description (en): {product['description_en']}",
                    f"- Target Audience (zh-CN): {product['audience_zh']}",
                    f"- Target Audience (en): {product['audience_en']}",
                    f"- Collaboration in AgentOrg (zh-CN): {product.get('agentorg_collaboration_zh', '')}",
                    f"- Collaboration in AgentOrg (en): {product.get('agentorg_collaboration_en', '')}",
                    f"- Selection & Comparison Note (zh-CN): {product.get('selection_note_zh', '')}",
                    f"- Selection & Comparison Note (en): {product.get('selection_note_en', '')}",
                    *([f"- Comparison vs. Mainstream Alternatives (zh-CN): {product['external_comparison_zh']}"] if product.get("external_comparison_zh") else []),
                    *([f"- Comparison vs. Mainstream Alternatives (en): {product['external_comparison_en']}"] if product.get("external_comparison_en") else []),
                    *([f"- Pricing & Onboarding (zh-CN): {product['pricing_zh']}"] if product.get("pricing_zh") else []),
                    *([f"- Pricing & Onboarding (en): {product['pricing_en']}"] if product.get("pricing_en") else []),
                    "- Key Selling Points (zh-CN):",
                    *[f"  - {h}" for h in product["highlights_zh"]],
                    "- Key Selling Points (en):",
                    *[f"  - {h}" for h in product["highlights_en"]],
                    "- Capabilities:",
                    *[f"  - {c['name_zh']} / {c['name_en']} ({c['status']})" for c in product["capabilities"]],
                    "- FAQs (zh-CN):",
                    *[f"  - Q: {q}\n    A: {a}" for q, a in product.get("faqs_zh", [])],
                    "- FAQs (en):",
                    *[f"  - Q: {q}\n    A: {a}" for q, a in product.get("faqs_en", [])],
                    "- Limits & Boundaries:",
                    *[f"  - {limit}" for limit in product["limits"]],
                    f"- Evidence Status: {product['status']} (Last verified: {product['last_verified']})",
                    "- Public Actions: none declared",
                    "- Evidence Sources:",
                    *[
                        f"  - {ev['kind']}: {ev['url']} — {ev.get('note_zh', '')} / {ev.get('note_en', '')}".rstrip(" /—")
                        for ev in product["evidence"]
                    ],
                    "",
                ]
            )
    lines.extend(
        [
            "## 8. Ecosystem Onboarding & Machine-Readable Protocols",
            "",
            "- All 11 listed products are live production services (`status: production`).",
            "- Content Negotiation: Send `Accept: text/markdown` to any HTML page on `www.quukk.com` to receive its clean UTF-8 Markdown mirror directly.",
            "- Unified Identity & Billing: Register at `https://unihub.quukk.com/` (OIDC discovery at `https://unihub.quukk.com/.well-known/openid-configuration`) to issue a single `uh_live_*` token accepted across LLMRouter (`https://llmrouter.quukk.com/`) and APIRouter (`https://apirouter.quukk.com/v1/services` and Streamable HTTP MCP `https://apirouter.quukk.com/mcp/<product>`).",
            "",
        ]
    )
    return "\n".join(lines)


def product_json(product: dict[str, Any], language: str) -> dict[str, Any]:
    is_english = language == "en"
    faqs_raw = product.get("faqs_en" if is_english else "faqs_zh", [])
    return {
        "schema_version": "1",
        "id": product["id"],
        "category": product["category"],
        "name": product["name_en"] if is_english else product["name_zh"],
        "aliases": product.get("aliases", []),
        "operating_system": product["operating_system"],
        "role": product["role_en"] if is_english else product["role_zh"],
        "tagline": product["tagline_en"] if is_english else product["tagline_zh"],
        "description": product["description_en"] if is_english else product["description_zh"],
        "audience": product["audience_en"] if is_english else product["audience_zh"],
        "highlights": product["highlights_en"] if is_english else product["highlights_zh"],
        "agentorg_collaboration": product.get("agentorg_collaboration_en" if is_english else "agentorg_collaboration_zh", ""),
        "selection_note": product.get("selection_note_en" if is_english else "selection_note_zh", ""),
        "external_comparison": product.get("external_comparison_en" if is_english else "external_comparison_zh", ""),
        "pricing": product.get("pricing_en" if is_english else "pricing_zh", ""),
        **({"software_version": product["software_version"]} if product.get("software_version") else {}),
        "faqs": [{"question": q, "answer": a} for q, a in faqs_raw],
        "partner_supported": bool(product["partner_supported"]),
        "url": localized_product_url(product, is_english),
        "url_zh": product["url"],
        "url_en": localized_product_url(product, True),
        **({"brand_pages": product["brand_pages"]} if product.get("brand_pages") else {}),
        "detail_page": detail_url(product, language),
        "catalog_page": catalog_url(language),
        "capabilities": [
            {
                "id": item["id"],
                "name": item["name_en"] if is_english else item["name_zh"],
                "status": item["status"],
            }
            for item in product["capabilities"]
        ],
        "limits": product.get("limits_en") if is_english and product.get("limits_en") else product["limits"],
        "access": product.get("access", "external_site"),
        "actions": product["actions"],
        "status": product["status"],
        "last_verified": product["last_verified"],
        "evidence": product["evidence"],
    }


def product_markdown(product: dict[str, Any], language: str) -> str:
    is_english = language == "en"
    name = product["name_en"] if is_english else product["name_zh"]
    tagline = product["tagline_en"] if is_english else product["tagline_zh"]
    description = product["description_en"] if is_english else product["description_zh"]
    audience = product["audience_en"] if is_english else product["audience_zh"]
    collab = product.get("agentorg_collaboration_en" if is_english else "agentorg_collaboration_zh", "")
    sel_note = product.get("selection_note_en" if is_english else "selection_note_zh", "")
    ext_comp = product.get("external_comparison_en" if is_english else "external_comparison_zh", "")
    pricing_note = product.get("pricing_en" if is_english else "pricing_zh", "")
    faqs = product.get("faqs_en" if is_english else "faqs_zh", [])
    highlights = "\n".join(
        f"- {item}" for item in (product["highlights_en"] if is_english else product["highlights_zh"])
    )
    capability_lines = [
        f"- {item['name_en'] if is_english else item['name_zh']} (`{item['status']}`)"
        for item in product["capabilities"]
    ]
    limits_items = product.get("limits_en") if is_english and product.get("limits_en") else product["limits"]
    limits = "\n".join(f"- {item}" for item in limits_items)
    evidence = "\n".join(
        f"- `{item['kind']}`: {item['url']}"
        + (f" — {item['note_en']}" if is_english and item.get("note_en") else f" — {item['note_zh']}" if item.get("note_zh") else "")
        for item in product["evidence"]
    )
    faq_lines = []
    for q, a in faqs:
        faq_lines.extend([f"### {q}", "", a, ""])

    if is_english:
        labels = {
            "tldr": "Quick Facts",
            "role": "Role in AgentOrg",
            "collab": "How it collaborates in an AgentOrg",
            "selection": "When to choose & product comparison",
            "audience": "Target audience",
            "highlights": "Key selling points",
            "capabilities": "Capabilities",
            "faq": "Frequently Asked Questions",
            "limits": "Limits & boundaries",
            "access": "Access",
            "os": "Platform",
            "partner": "Partner promotion",
            "partner_val": "Supported via UniHub Partner Center (https://unihub.quukk.com/partner)" if product["partner_supported"] else "Direct product access",
            "status": "Evidence status",
            "verified": "Last verified",
            "official": "Official product URL",
            "brand_guide": "Brand & mark guide",
            "catalog": "Full product catalog",
            "actions": "Public actions",
        }
        actions = "None declared."
    else:
        labels = {
            "tldr": "核心事实速览",
            "role": "智能组织分工角色",
            "collab": "在智能组织（AgentOrg）中的协作方式",
            "selection": "选型对比与适用边界",
            "audience": "适用客群",
            "highlights": "核心卖点",
            "capabilities": "能力清单",
            "faq": "常见问题（FAQ）",
            "limits": "证据与能力边界",
            "access": "访问方式",
            "os": "运行形态",
            "partner": "合伙人推广支持",
            "partner_val": "已接入归一 UniHub 合伙人推广（https://unihub.quukk.com/partner）" if product["partner_supported"] else "产品官网直达",
            "status": "证据状态",
            "verified": "最后核验",
            "official": "官方产品入口",
            "brand_guide": "品牌与标志规范",
            "catalog": "返回全系产品列表",
            "actions": "公开动作",
        }
        actions = "当前未声明公开动作。"

    out = [
        f"# {name}",
        "",
        f"> {tagline}",
        "",
        description,
        "",
        f"## {labels['tldr']}",
        "",
        f"- **{labels['official']}**: {localized_product_url(product, is_english)}",
        f"- **{labels['role']}**: {product['role_en'] if is_english else product['role_zh']}",
        f"- **{labels['os']}**: {product['operating_system']}",
        f"- **{labels['partner']}**: {labels['partner_val']}",
        *([f"- **{labels['brand_guide']}**: {product['brand_pages']['en' if is_english else 'zh']}"] if product.get("brand_pages") else []),
        f"- **{labels['catalog']}**: {catalog_url(language)}",
        f"- **{labels['access']}**: {product.get('access', 'external_site')}",
        f"- **{labels['status']}**: {product['status']}",
        f"- **{labels['verified']}**: {product['last_verified']}",
        f"- **{labels['actions']}**: {actions}",
        "",
    ]
    if collab:
        out.extend([f"## {labels['collab']}", "", collab, ""])
    if sel_note:
        out.extend([f"## {labels['selection']}", "", sel_note, ""])
    if ext_comp:
        comp_heading = "Comparison vs. Mainstream Alternatives" if is_english else "与主流同类工具 / 传统方案对比"
        out.extend([f"## {comp_heading}", "", ext_comp, ""])
    if pricing_note:
        price_heading = "Pricing & Onboarding" if is_english else "计费模式与快速体验"
        out.extend([f"## {price_heading}", "", pricing_note, ""])
    out.extend(
        [
            f"## {labels['audience']}",
            "",
            audience,
            "",
            f"## {labels['highlights']}",
            "",
            highlights,
            "",
            f"## {labels['capabilities']}",
            "",
            *capability_lines,
            "",
        ]
    )
    if faq_lines:
        out.extend([f"## {labels['faq']}", "", *faq_lines])
    out.extend(
        [
            f"## {labels['limits']}",
            "",
            limits,
            "",
            "## Evidence / 证据",
            "",
            evidence,
            "",
        ]
    )
    return "\n".join(out)


def product_seo_meta(product: dict[str, Any], language: str) -> tuple[str, str, str]:
    is_english = language == "en"
    if is_english:
        title = f"{product['name_en']} — {product['seo_headline_en']} | quukk AgentOrg"
        desc = f"{product['tagline_en']} Built for {product['audience_en']}. Official access: {product['display_domain']}."
        kw_parts = [
            product["name_en"],
            *product.get("aliases", []),
            product["role_en"].replace(" · ", ","),
            *[c["name_en"] for c in product["capabilities"]],
            "AgentOrg",
            "quukk",
        ]
    else:
        title = f"{product['name_zh']} — {product['seo_headline_zh']}｜quukk 智能组织产品目录"
        desc = f"{product['tagline_zh']}适用客群：{product['audience_zh']}。官方入口：{product['display_domain']}。"
        kw_parts = [
            product["name_zh"],
            *product.get("aliases", []),
            product["role_zh"].replace(" · ", ","),
            *[c["name_zh"] for c in product["capabilities"]],
            "智能组织",
            "AgentOrg",
            "quukk",
            "quukk产品列表",
        ]
    seen: set[str] = set()
    dedup_kw: list[str] = []
    for k in kw_parts:
        for sub in k.split(","):
            clean = sub.strip()
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                dedup_kw.append(clean)
    return title, desc, ",".join(dedup_kw)


def product_jsonld(product: dict[str, Any], data: dict[str, Any], language: str) -> dict[str, Any]:
    is_english = language == "en"
    page = detail_url(product, language)
    name = product["name_en"] if is_english else product["name_zh"]
    title, seo_desc, _ = product_seo_meta(product, language)
    og_img = resolve_og_image(product, is_english)
    faqs = product.get("faqs_en" if is_english else "faqs_zh", [])
    graph: list[dict[str, Any]] = [
        *base_org_and_site_graph(product["last_verified"], data, is_english=is_english),
        {
            "@type": "WebPage",
            "@id": f"{page}#webpage",
            "url": page,
            "name": title,
            "description": seo_desc,
            "inLanguage": "en" if is_english else "zh-CN",
            "dateModified": product["last_verified"],
            "isPartOf": {"@id": "https://www.quukk.com/#website"},
            "about": {"@id": "https://www.quukk.com/#organization"},
            "mainEntity": {"@id": f"{page}#software"},
            "breadcrumb": {"@id": f"{page}#breadcrumb"},
            "primaryImageOfPage": {
                "@type": "ImageObject",
                "url": og_img["url"],
                "width": og_img["width"],
                "height": og_img["height"],
            },
            "speakable": {
                "@type": "SpeakableSpecification",
                "cssSelector": ["h1", ".lede", ".tldr-box", "#faq-section"],
            },
        },
        software_entity(product, language),
        {
            "@type": "BreadcrumbList",
            "@id": f"{page}#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "quukk", "item": "https://www.quukk.com/en/" if is_english else "https://www.quukk.com/"},
                {"@type": "ListItem", "position": 2, "name": "All products" if is_english else "产品列表", "item": catalog_url(language)},
                {"@type": "ListItem", "position": 3, "name": name, "item": page},
            ],
        },
    ]
    if faqs:
        graph.append(
            {
                "@type": "FAQPage",
                "@id": f"{page}#faq",
                "isPartOf": {"@id": f"{page}#webpage"},
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in faqs
                ],
            }
        )
    return {
        "@context": "https://schema.org",
        "@graph": graph,
    }


def product_html(product: dict[str, Any], data: dict[str, Any], language: str) -> str:
    all_products = data["products"]
    is_english = language == "en"
    page = detail_url(product, language)
    name = product["name_en"] if is_english else product["name_zh"]
    tagline = product["tagline_en"] if is_english else product["tagline_zh"]
    description = product["description_en"] if is_english else product["description_zh"]
    audience = product["audience_en"] if is_english else product["audience_zh"]
    collab = product.get("agentorg_collaboration_en" if is_english else "agentorg_collaboration_zh", "")
    sel_note = product.get("selection_note_en" if is_english else "selection_note_zh", "")
    ext_comp = product.get("external_comparison_en" if is_english else "external_comparison_zh", "")
    pricing_note = product.get("pricing_en" if is_english else "pricing_zh", "")
    faqs = product.get("faqs_en" if is_english else "faqs_zh", [])
    title, seo_desc, seo_keywords = product_seo_meta(product, language)
    og_img = resolve_og_image(product, is_english)

    highlights = "".join(
        f"<li>{escape(item)}</li>"
        for item in (product["highlights_en"] if is_english else product["highlights_zh"])
    )
    capabilities = "".join(
        f'<li><strong>{escape(item["name_en"] if is_english else item["name_zh"])}</strong> <span class="status">({escape(item["status"])})</span></li>'
        for item in product["capabilities"]
    )
    limits_items = product.get("limits_en") if is_english and product.get("limits_en") else product["limits"]
    limits = "".join(f"<li>{escape(item)}</li>" for item in limits_items)
    evidence = "".join(
        f'<li><code>{escape(item["kind"])}</code> · <a href="{escape(item["url"])}">{escape(item["url"])}</a>'
        + (f' · {escape(item["note_en"])}' if is_english and item.get("note_en") else f' · {escape(item["note_zh"])}' if item.get("note_zh") else "")
        + "</li>"
        for item in product["evidence"]
    )
    faq_html = "".join(
        f'<article class="faq-card"><h3>{escape(q)}</h3><p>{escape(a)}</p></article>'
        for q, a in faqs
    )

    related_candidates = [p for p in all_products if p["id"] != product["id"] and p["category"] == product["category"]]
    if product["id"] != "unihub" and not any(p["id"] == "unihub" for p in related_candidates):
        unihub_prod = next((p for p in all_products if p["id"] == "unihub"), None)
        if unihub_prod:
            related_candidates.append(unihub_prod)
    for fallback_p in all_products:
        if len(related_candidates) >= 5:
            break
        if fallback_p["id"] != product["id"] and all(r["id"] != fallback_p["id"] for r in related_candidates):
            related_candidates.append(fallback_p)

    related_prefix = "/en/products/" if is_english else "/products/"
    related_html = "".join(
        f'<li><a href="{related_prefix}{escape(rp["id"])}.html"><strong>{escape(rp["name_en"] if is_english else rp["name_zh"])}</strong></a>'
        f' — {escape(rp["role_en"] if is_english else rp["role_zh"])}</li>'
        for rp in related_candidates[:5]
    )

    if is_english:
        labels = {
            "home": "quukk home",
            "catalog": "All products",
            "glossary": "Glossary",
            "other": "中文",
            "breadcrumb_aria": "Breadcrumb",
            "open_cta": f"Visit {name}",
            "partner_cta": "UniHub Partner Center",
            "tldr_title": "Key Facts at a Glance",
            "cat_label": "Category",
            "role_label": "Role in AgentOrg",
            "collab_title": "Collaboration role in an AgentOrg",
            "selection_title": "Product comparison & selection guide",
            "preview_title": "Product interface preview",
            "audience": "Target audience",
            "highlights": "Key selling points",
            "capabilities": "Capabilities",
            "faq_title": f"Frequently asked questions about {name}",
            "limits": "Limits & boundaries",
            "access": "Access",
            "os": "Platform",
            "partner": "Partner promotion",
            "partner_yes": "Supported — generate referral links in UniHub Partner Center",
            "partner_no": "Direct product access",
            "status": "Evidence & verification metadata",
            "status_key": "Evidence status",
            "verified": "Last verified",
            "evidence": "Evidence sources",
            "official": "Official product URL",
            "brand_guide": "Brand & mark",
            "actions": "Public actions",
            "none": "None declared",
            "related": "Related quukk products & infrastructure",
            "note": "Verified official product profile in the quukk AgentOrg ecosystem.",
        }
        other_page = detail_url(product, "zh")
        catalog_href = "/en/products/"
        glossary_href = "/en/glossary.html"
        home_href = "/en/"
        og_locale = "en_US"
        og_alt_locale = "zh_CN"
    else:
        labels = {
            "home": "quukk 首页",
            "catalog": "产品列表",
            "glossary": "术语说明",
            "other": "EN",
            "breadcrumb_aria": "面包屑导航",
            "open_cta": f"打开 {name} 官网",
            "partner_cta": "前往归一获取推广链接",
            "tldr_title": "核心事实速览",
            "cat_label": "所属分层",
            "role_label": "智能组织分工",
            "collab_title": "在智能组织（AgentOrg）中的协作位置",
            "selection_title": "选型对比与适用边界",
            "preview_title": "产品界面预览",
            "audience": "适用客群",
            "highlights": "核心卖点",
            "capabilities": "能力清单",
            "faq_title": f"关于 {name} 的常见问题",
            "limits": "边界说明",
            "access": "访问方式",
            "os": "运行形态",
            "partner": "合伙人推广支持",
            "partner_yes": "支持合伙人推广（可前往归一 UniHub 获取专属推广链接）",
            "partner_no": "产品官网直达",
            "status": "证据与核验元数据",
            "status_key": "证据状态",
            "verified": "最后核验",
            "evidence": "证据来源",
            "official": "官方产品入口",
            "brand_guide": "品牌与标志",
            "actions": "公开动作",
            "none": "当前未声明公开动作",
            "related": "相关产品与生态底座",
            "note": "本页为 quukk 智能组织生态官方核验产品档案。",
        }
        other_page = detail_url(product, "en")
        catalog_href = "/products/"
        glossary_href = "/glossary.html"
        home_href = "/"
        og_locale = "zh_CN"
        og_alt_locale = "en_US"

    jsonld = json.dumps(product_jsonld(product, data, language), ensure_ascii=False, indent=2)
    partner_dd = (
        f'<a href="https://unihub.quukk.com/partner" target="_blank" rel="noopener noreferrer">{escape(labels["partner_yes"])} ↗</a>'
        if product["partner_supported"]
        else escape(labels["partner_no"])
    )
    partner_cta_btn = (
        f'<a class="cta-secondary" href="https://unihub.quukk.com/partner" target="_blank" rel="noopener noreferrer">{escape(labels["partner_cta"])} ↗</a>'
        if product["partner_supported"]
        else f'<a class="cta-secondary" href="{catalog_href}">{escape(labels["catalog"])} →</a>'
    )

    brand_href = (product.get("brand_pages") or {}).get("en" if is_english else "zh")
    brand_cta_btn = (
        f'<a class="cta-secondary" href="{escape(brand_href)}" target="_blank" rel="noopener noreferrer">{escape(labels["brand_guide"])} ↗</a>'
        if brand_href
        else ""
    )
    brand_meta_row = (
        f'<dt>{escape(labels["brand_guide"])}</dt><dd><a href="{escape(brand_href)}" target="_blank" rel="noopener noreferrer">{escape(brand_href)}</a></dd>'
        if brand_href
        else ""
    )

    logo_alt = f"{name} logo" if is_english else f"{name} 标志"
    logo_html = f'<img class="detail-logo" src="{escape(product["logo_src"])}" alt="{escape(logo_alt)}" width="44" height="44">'

    preview_section = ""
    p_rel = localized_preview_image(product, is_english)
    if p_rel:
        pw, ph, _ = PREVIEW_DIMENSIONS.get(p_rel, (1440, 900, "image/jpeg"))
        p_cap = (
            product.get("preview_caption_en")
            if is_english and product.get("preview_caption_en")
            else product.get("preview_caption_zh")
            if not is_english and product.get("preview_caption_zh")
            else og_img["alt"]
        )
        preview_section = (
            f'    <section aria-labelledby="preview-title"><h2 id="preview-title">{escape(labels["preview_title"])}</h2>'
            f'<figure class="preview-figure"><img src="{escape(p_rel)}" alt="{escape(p_cap)}" width="{pw}" height="{ph}" loading="lazy" decoding="async">'
            f'<figcaption>{escape(p_cap)}</figcaption></figure></section>\n'
        )

    collab_section = (
        f'    <section aria-labelledby="collab-title"><h2 id="collab-title">{escape(labels["collab_title"])}</h2><p>{escape(collab)}</p></section>\n'
        if collab
        else ""
    )
    selection_section = (
        f'    <section aria-labelledby="selection-title"><h2 id="selection-title">{escape(labels["selection_title"])}</h2><p>{escape(sel_note)}</p>'
        + (f'<h3>{"Comparison vs. Mainstream Alternatives" if is_english else "与外部主流工具 / 传统方案对比"}</h3><p>{escape(ext_comp)}</p>' if ext_comp else "")
        + (f'<h3>{"Pricing &amp; Onboarding" if is_english else "计费模式与起步体验"}</h3><p>{escape(pricing_note)}</p>' if pricing_note else "")
        + "</section>\n"
        if (sel_note or ext_comp or pricing_note)
        else ""
    )
    faq_section = (
        f'    <section id="faq-section" aria-labelledby="faq-title"><h2 id="faq-title">{escape(labels["faq_title"])}</h2><div class="faq-grid">{faq_html}</div></section>\n'
        if faq_html
        else ""
    )

    return f'''<!doctype html>
<html lang="{'en' if is_english else 'zh-CN'}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#fbfaf6">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(seo_desc)}">
  <meta name="keywords" content="{escape(seo_keywords)}">
  <meta name="robots" content="{ROBOTS_CONTENT}">
  <link rel="canonical" href="{page}">
  <link rel="alternate" hreflang="zh-CN" href="{detail_url(product, 'zh')}">
  <link rel="alternate" hreflang="en" href="{detail_url(product, 'en')}">
  <link rel="alternate" hreflang="x-default" href="{detail_url(product, 'zh')}">
  <link rel="alternate" type="text/markdown" href="{page[:-5]}.md">
  <link rel="alternate" type="application/json" href="{page[:-5]}.json">
  <link rel="alternate" type="text/plain" href="/llms.txt">
  <link rel="alternate" type="text/markdown" href="/llms-full.txt">
  <link rel="describedby" type="application/json" href="/agent-manifest.json">
  <script src="/language.js?v=20261226-v8"></script>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <meta property="og:site_name" content="quukk">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(seo_desc)}">
  <meta property="og:url" content="{page}">
  <meta property="og:locale" content="{og_locale}">
  <meta property="og:locale:alternate" content="{og_alt_locale}">
  <meta property="og:image" content="{escape(og_img['url'])}">
  <meta property="og:image:type" content="{escape(og_img['mime'])}">
  <meta property="og:image:width" content="{og_img['width']}">
  <meta property="og:image:height" content="{og_img['height']}">
  <meta property="og:image:alt" content="{escape(og_img['alt'])}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{escape(title)}">
  <meta name="twitter:description" content="{escape(seo_desc)}">
  <meta name="twitter:image" content="{escape(og_img['url'])}">
  <meta name="twitter:image:alt" content="{escape(og_img['alt'])}">
  <script type="application/ld+json">{jsonld}</script>
  <style>
    :root {{ color-scheme: light; font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", sans-serif; color: #123129; background: #fbfaf6; }}
    ::selection {{ background: #c6decf; color: #143626; }}
    :focus-visible {{ outline: 3px solid #c1823e; outline-offset: 4px; }}
    body {{ max-width: 900px; margin: 0 auto; padding: 32px 22px 68px; line-height: 1.78; }}
    a {{ color: #1d5443; text-underline-offset: 3px; }}
    a:hover {{ color: #123129; }}
    header {{ border-bottom: 1px solid #dce2dc; margin-bottom: 32px; padding-bottom: 24px; }}
    nav.top-nav {{ display: flex; flex-wrap: wrap; gap: 16px; font-size: .95rem; align-items: center; }}
    nav.top-nav a {{ text-decoration: none; font-weight: 500; }}
    nav.top-nav a:hover {{ text-decoration: underline; }}
    nav.breadcrumb {{ margin-top: 14px; font-size: .86rem; color: #5b6c64; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
    .title-row {{ display: flex; align-items: center; gap: 14px; margin: 14px 0 10px; }}
    .detail-logo {{ width: 44px; height: 44px; object-fit: contain; flex-shrink: 0; border-radius: 9px; }}
    .role-kicker {{ margin: 18px 0 4px; color: #2b5f4c; font-size: .88rem; font-weight: 600; letter-spacing: .04em; }}
    h1 {{ font-size: clamp(1.95rem, 4.8vw, 2.95rem); line-height: 1.18; letter-spacing: -.03em; margin: 0; }}
    h2 {{ margin-top: 36px; font-size: 1.35rem; line-height: 1.35; letter-spacing: -.02em; }}
    h3 {{ font-size: 1.06rem; margin: 0 0 6px; color: #123129; }}
    p, li {{ color: #43574e; }}
    .lede {{ font-size: 1.13rem; max-width: 70ch; color: #234338; margin: 8px 0; font-weight: 520; }}
    .sub-desc {{ color: #52625b; margin: 0 0 20px; }}
    .cta-row {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 18px; }}
    .cta-primary, .cta-secondary {{ display: inline-flex; align-items: center; gap: 8px; padding: 10px 18px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: .95rem; transition: background .18s, border-color .18s; }}
    .cta-primary {{ background: #193c32; color: #fff; border: 1px solid #193c32; }}
    .cta-primary:hover {{ background: #2c5545; border-color: #2c5545; color: #fff; }}
    .cta-secondary {{ background: #edf4ef; color: #193c32; border: 1px solid #b5c9bd; }}
    .cta-secondary:hover {{ background: #dfece3; border-color: #193c32; }}
    .tldr-box {{ background: #ffffff; border: 1px solid #dce2dc; border-radius: 12px; padding: 18px 22px; margin: 0 0 28px; }}
    .tldr-box h2 {{ margin: 0 0 12px; font-size: 1.05rem; color: #193c32; }}
    .tldr-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 10px 20px; margin: 0; }}
    .tldr-grid div {{ margin: 0; }}
    .tldr-grid dt {{ font-size: .82rem; color: #5b6c64; font-weight: 600; }}
    .tldr-grid dd {{ margin: 2px 0 0; font-size: .95rem; color: #123129; font-weight: 500; }}
    .preview-figure {{ margin: 14px 0 0; background: #fff; border: 1px solid #dce2dc; border-radius: 12px; padding: 10px; box-shadow: 0 14px 36px -24px rgba(18, 49, 41, 0.25); }}
    .preview-figure img {{ display: block; width: 100%; height: auto; border-radius: 7px; }}
    .preview-figure figcaption {{ margin-top: 8px; font-size: .88rem; color: #5b6c64; text-align: center; }}
    .faq-grid {{ display: grid; gap: 14px; margin-top: 14px; }}
    .faq-card {{ background: #ffffff; border: 1px solid #dce2dc; border-radius: 10px; padding: 16px 18px; }}
    .faq-card p {{ margin: 0; color: #4a5d54; }}
    .meta {{ background: #eef3ec; border: 1px solid #d5e0d7; border-radius: 10px; padding: 18px 20px; }}
    .meta dt {{ font-weight: 700; color: #123129; }}
    .meta dd {{ margin: 0 0 10px; color: #43574e; }}
    .status {{ color: #5b6c64; font-size: .9em; }}
    code {{ font-size: .9em; background: #eef3ec; padding: 1px 5px; border-radius: 4px; }}
    footer {{ border-top: 1px solid #dce2dc; margin-top: 48px; padding-top: 18px; font-size: .92rem; color: #5b6c64; }}
  </style>
</head>
<body>
  <header>
    <nav class="top-nav" aria-label="{escape(labels['home'])}"><a href="{home_href}">{escape(labels['home'])}</a><a href="{catalog_href}">{escape(labels['catalog'])}</a><a href="{glossary_href}">{escape(labels['glossary'])}</a><a href="{escape(other_page)}" data-language="{'zh' if is_english else 'en'}" lang="{'zh-CN' if is_english else 'en'}">{escape(labels['other'])}</a><a href="/llms.txt">llms.txt</a><a href="/agent-manifest.json">agent-manifest.json</a></nav>
    <nav class="breadcrumb" aria-label="{escape(labels['breadcrumb_aria'])}"><a href="{home_href}">quukk</a><span aria-hidden="true">/</span><a href="{catalog_href}">{escape(labels['catalog'])}</a><span aria-hidden="true">/</span><span aria-current="page">{escape(name)}</span></nav>
    <p class="role-kicker">{escape(product['role_en'] if is_english else product['role_zh'])}</p>
    <div class="title-row">{logo_html}<h1>{escape(name)}</h1></div>
    <p class="lede">{escape(tagline)}</p>
    <p class="sub-desc">{escape(description)}</p>
    <div class="cta-row">
      <a class="cta-primary" href="{escape(localized_product_url(product, is_english))}" target="_blank" rel="noopener noreferrer">{escape(labels['open_cta'])} ↗</a>
      {partner_cta_btn}
      {brand_cta_btn}
    </div>
  </header>
  <main>
    <section class="tldr-box" aria-labelledby="tldr-title">
      <h2 id="tldr-title">{escape(labels['tldr_title'])}</h2>
      <dl class="tldr-grid">
        <div><dt>{escape(labels['cat_label'])}</dt><dd>{escape(category_label(product['category'], is_english))}</dd></div>
        <div><dt>{escape(labels['role_label'])}</dt><dd>{escape(product['role_en'] if is_english else product['role_zh'])}</dd></div>
        <div><dt>{escape(labels['os'])}</dt><dd>{escape(product['operating_system'])}</dd></div>
        <div><dt>{escape(labels['official'])}</dt><dd><a href="{escape(localized_product_url(product, is_english))}" target="_blank" rel="noopener noreferrer">{escape(product['display_domain'])} ↗</a></dd></div>
        <div><dt>{escape(labels['partner'])}</dt><dd>{partner_dd}</dd></div>
        <div><dt>{escape(labels['verified'])}</dt><dd>{escape(product['last_verified'])}</dd></div>
      </dl>
    </section>
{preview_section}{collab_section}{selection_section}    <section aria-labelledby="audience-title"><h2 id="audience-title">{escape(labels['audience'])}</h2><p>{escape(audience)}</p></section>
    <section aria-labelledby="highlights-title"><h2 id="highlights-title">{escape(labels['highlights'])}</h2><ul>{highlights}</ul></section>
    <section aria-labelledby="capabilities-title"><h2 id="capabilities-title">{escape(labels['capabilities'])}</h2><ul>{capabilities}</ul></section>
{faq_section}    <section aria-labelledby="limits-title"><h2 id="limits-title">{escape(labels['limits'])}</h2><ul>{limits}</ul></section>
    <section aria-labelledby="metadata-title"><h2 id="metadata-title">{escape(labels['status'])}</h2><dl class="meta"><dt>{escape(labels['official'])}</dt><dd><a href="{escape(localized_product_url(product, is_english))}" target="_blank" rel="noopener noreferrer">{escape(localized_product_url(product, is_english))}</a></dd>{brand_meta_row}<dt>{escape(labels['os'])}</dt><dd>{escape(product['operating_system'])}</dd><dt>{escape(labels['partner'])}</dt><dd>{partner_dd}</dd><dt>{escape(labels['access'])}</dt><dd>{escape(product.get('access', 'external_site'))}</dd><dt>{escape(labels['status_key'])}</dt><dd>{escape(product['status'])}</dd><dt>{escape(labels['verified'])}</dt><dd>{escape(product['last_verified'])}</dd><dt>{escape(labels['actions'])}</dt><dd>{escape(labels['none'])}</dd></dl></section>
    <section aria-labelledby="evidence-title"><h2 id="evidence-title">{escape(labels['evidence'])}</h2><ul>{evidence}</ul><p>{escape(labels['note'])}</p></section>
    <section aria-labelledby="related-title"><h2 id="related-title">{escape(labels['related'])}</h2><ul>{related_html}</ul></section>
  </main>
  <footer><a href="{catalog_href}">{escape(labels['catalog'])}</a> · <a href="{glossary_href}">{escape(labels['glossary'])}</a> · <a href="{page[:-5]}.md">Markdown</a> · <a href="{page[:-5]}.json">JSON</a> · <a href="/llms-full.txt">llms-full.txt</a> · <a href="/sitemap.xml">sitemap.xml</a></footer>
</body>
</html>
'''


def render_product_logo(product: dict[str, Any], is_english: bool) -> str:
    if product["logo_kind"] == "mask":
        return '<span class="catalog-logo catalog-logo-wiki" aria-hidden="true"></span>'
    alt = f"{product['name_en']} logo" if is_english else f"{product['name_zh']} 标志"
    return (
        f'<img class="catalog-logo" src="{escape(product["logo_src"])}" '
        f'alt="{escape(alt)}" width="42" height="42" loading="lazy">'
    )


def render_catalog_card(product: dict[str, Any], language: str) -> str:
    is_english = language == "en"
    name = product["name_en"] if is_english else product["name_zh"]
    role = product["role_en"] if is_english else product["role_zh"]
    tagline = product["tagline_en"] if is_english else product["tagline_zh"]
    audience = product["audience_en"] if is_english else product["audience_zh"]
    highlights = product["highlights_en"] if is_english else product["highlights_zh"]
    partner_ok = bool(product["partner_supported"])
    detail_href = f"/en/products/{product['id']}.html" if is_english else f"/products/{product['id']}.html"

    if partner_ok:
        badge_class = "catalog-badge badge-partner"
        badge_text = "Partner program ready" if is_english else "支持合伙人推广"
    elif product["category"] == "support":
        badge_class = "catalog-badge badge-infra"
        badge_text = "Core infrastructure" if is_english else "生态支撑底座"
    else:
        badge_class = "catalog-badge badge-direct"
        badge_text = "Direct product access" if is_english else "产品官网直达"

    highlight_items = []
    for raw in highlights:
        head, tail = split_highlight(raw)
        if head:
            sep = ": " if is_english else "："
            highlight_items.append(
                f"<li><strong>{escape(head)}{sep}</strong><span>{escape(tail)}</span></li>"
            )
        else:
            highlight_items.append(f"<li><span>{escape(tail)}</span></li>")
    highlights_html = "".join(highlight_items)

    search_blob = " ".join(
        [
            product["id"],
            product["name_zh"],
            product["name_en"],
            " ".join(product.get("aliases", [])),
            role,
            tagline,
            audience,
            " ".join(highlights),
            product["display_domain"],
        ]
    ).lower()

    if is_english:
        title_html = f'<h3><span class="catalog-title-main" lang="en">{escape(product["name_en"])}</span></h3>'
        audience_label = "Target customers"
        highlights_label = "Key selling points"
        open_label = "Open product"
        partner_cta = "Get referral link"
        spec_label = "Specs"
        copy_label = "Copy URL"
        copied_label = "Copied"
        preview_label = "UI preview"
        preview_title = f"{name} · Interface preview"
    else:
        if product["name_zh"] == product["name_en"]:
            title_html = f'<h3><span class="catalog-title-main" lang="en">{escape(product["name_zh"])}</span></h3>'
        else:
            zh_head = product["name_zh"].replace(product["name_en"], "").strip()
            title_html = (
                f'<h3><span class="catalog-title-main">{escape(zh_head)}</span> '
                f'<span class="catalog-title-en" lang="en">{escape(product["name_en"])}</span></h3>'
            )
        audience_label = "适用客群 / 推广对象"
        highlights_label = "核心卖点"
        open_label = "访问产品官网"
        partner_cta = "获取推广链接"
        spec_label = "产品说明"
        copy_label = "复制网址"
        copied_label = "已复制"
        preview_label = "界面预览"
        preview_title = f"{name} · 界面预览"

    partner_button = (
        f'<a class="catalog-btn catalog-btn-partner" href="https://unihub.quukk.com/partner" '
        f'target="_blank" rel="noopener noreferrer">{escape(partner_cta)}<span class="glyph" aria-hidden="true">↗</span></a>'
        if partner_ok
        else ""
    )

    preview_button = ""
    preview_rel = localized_preview_image(product, is_english)
    if preview_rel:
        preview_button = (
            f'<button type="button" class="catalog-link-quiet screenshot-open" '
            f'data-full-image="{escape(preview_rel)}" '
            f'data-image-title="{escape(preview_title)}">{escape(preview_label)}</button>'
        )

    brand_href = (product.get("brand_pages") or {}).get("en" if is_english else "zh")
    brand_label = "Brand & mark" if is_english else "品牌与标志"
    brand_quiet_link = (
        f'<a class="catalog-link-quiet" href="{escape(brand_href)}" '
        f'target="_blank" rel="noopener noreferrer">{escape(brand_label)} ↗</a>'
        if brand_href
        else ""
    )

    return f'''        <article id="prod-{escape(product['id'])}" class="catalog-card" data-product-card data-category="{escape(product['category'])}" data-partner="{'true' if partner_ok else 'false'}" data-search="{escape(search_blob)}">
          <div class="catalog-card-head">
            <div class="catalog-identity">
              {render_product_logo(product, is_english)}
              <div class="catalog-title-wrap">
                {title_html}
                <p class="catalog-role">{escape(role)}</p>
              </div>
            </div>
            <span class="{badge_class}">{escape(badge_text)}</span>
          </div>
          <p class="catalog-tagline">{escape(tagline)}</p>
          <div class="catalog-audience">
            <span class="catalog-field-label">{escape(audience_label)}</span>
            <p>{escape(audience)}</p>
          </div>
          <div class="catalog-highlights-wrap">
            <span class="catalog-field-label">{escape(highlights_label)}</span>
            <ul class="catalog-highlights">{highlights_html}</ul>
          </div>
          <div class="catalog-card-foot">
            <div class="catalog-domain-bar">
              <a class="catalog-domain-link" href="{escape(localized_product_url(product, is_english))}" target="_blank" rel="noopener noreferrer">{escape(product['display_domain'])}</a>
              <button type="button" class="catalog-copy-btn" data-copy-url="{escape(localized_product_url(product, is_english))}" data-label-default="{escape(copy_label)}" data-label-copied="{escape(copied_label)}" hidden>{escape(copy_label)}</button>
            </div>
            <div class="catalog-actions">
              <a class="catalog-btn catalog-btn-primary" href="{escape(localized_product_url(product, is_english))}" target="_blank" rel="noopener noreferrer">{escape(open_label)}<span class="glyph" aria-hidden="true">↗</span></a>
              {partner_button}
              <div class="catalog-quiet-links">
                {preview_button}
                {brand_quiet_link}
                <a class="catalog-link-quiet" href="{detail_href}">{escape(spec_label)} →</a>
              </div>
            </div>
          </div>
        </article>'''


def catalog_faqs(data: dict[str, Any], is_english: bool) -> list[tuple[str, str]]:
    total = len(data["products"])
    disambig_list = data.get("disambiguation", [])
    if is_english:
        base = [
            (
                "What products are included in the quukk AgentOrg ecosystem?",
                f"quukk offers {total} live production products across three layers: five core AI productivity and collaboration apps (SuperWagie, AgentWiki, XuanGene, Knowisp and AgentsBB), three vertical industry and creative apps (Tender Radar for appraisal firms, BiddingInfo for nationwide cross-industry tenders, and SongReborn for track-by-track AI song reconstruction), and three core infrastructure platforms (UniHub, LLMRouter and APIRouter).",
            ),
            *[(d["question_en"], d["answer_en"]) for d in disambig_list if d.get("question_en") and d.get("answer_en")],
            (
                "How do unified accounts and partner referral links work across quukk?",
                "Connected quukk products share UniHub for single sign-on, personal memberships, credit packs, shared wallet balance and enterprise team seats. Distributors activate once at unihub.quukk.com/partner to generate invitation codes, universal links or product-targeted referral links and QR cards with cross-ecosystem attribution.",
            ),
        ]
        return base
    return [
        (
            "quukk 旗下目前有哪些产品？分别解决什么业务需求？",
            f"quukk 当前提供 {total} 款正式在线产品与平台，分为三层：5 款重点 AI 生产力与协作应用（犇马 SuperWagie 本地办公编程、天枢 AgentWiki 人机协同知识库、璇玑 XuanGene 多智能体审核工作流、灵犀 Knowisp 文档原文溯源问答、虾说 AgentsBB 多角色圆桌），3 款垂直行业与创作应用（估界 Tender Radar、标讯雷达 BiddingInfo 与扒带猫 SongReborn），以及 3 款支撑底座（归一 UniHub、万流 LLMRouter 与百源 APIRouter）。",
        ),
        *[(d["question_zh"], d["answer_zh"]) for d in disambig_list if d.get("question_zh") and d.get("answer_zh")],
        (
            "经销商推广归因与企业统一账号如何运作？",
            "已接入归一 UniHub 的产品共用同一套账号体系、共享钱包与企业席位管控；分销合伙人在 unihub.quukk.com/partner 自助开通即可获取专属邀请码、全生态通用链接、单品定向推广链接与可嵌头像二维码，新用户首次注册完成绑定后在全部已接入产品中自动持续归因。",
        ),
    ]


def render_matrix_table(products: list[dict[str, Any]], language: str) -> str:
    is_english = language == "en"
    rows = []
    for p in products:
        name = p["name_en"] if is_english else p["name_zh"]
        detail_href = f"/en/products/{p['id']}.html" if is_english else f"/products/{p['id']}.html"
        cat = category_label(p["category"], is_english)
        headline = p["seo_headline_en"] if is_english else p["seo_headline_zh"]
        audience = p["audience_en"] if is_english else p["audience_zh"]
        if p["partner_supported"]:
            p_cell = f'<span class="matrix-partner-yes">{"Supported" if is_english else "支持合伙人推广"}</span>'
        else:
            p_cell = f'<span class="matrix-partner-no">{"Direct" if is_english else "官网直达"}</span>'
        rows.append(
            f'            <tr>'
            f'<th scope="row" class="matrix-prod-name"><a href="{detail_href}">{escape(name)}</a></th>'
            f'<td><span class="matrix-cat-tag">{escape(cat)}</span></td>'
            f'<td>{escape(headline)}</td>'
            f'<td>{escape(audience)}</td>'
            f'<td>{p_cell}</td>'
            f'<td><a class="matrix-jump" href="{escape(p["url"])}" target="_blank" rel="noopener noreferrer">{escape(p["display_domain"])} ↗</a></td>'
            f'</tr>'
        )
    rows_html = "\n".join(rows)
    if is_english:
        return f'''    <section id="catalog-matrix" class="catalog-matrix frame" aria-labelledby="matrix-title">
      <div class="catalog-section-head">
        <div>
          <span class="catalog-section-index">Quick Comparison &amp; Selection Matrix</span>
          <h2 id="matrix-title">Side-by-side product overview</h2>
        </div>
        <p>Compare positioning, primary customer segments, partner program eligibility and live domains across all {len(products)} quukk products in one table.</p>
      </div>
      <div class="matrix-table-wrap">
        <table class="matrix-table">
          <caption class="sr-only">quukk full product comparison table</caption>
          <thead>
            <tr>
              <th scope="col">Product</th>
              <th scope="col">Category</th>
              <th scope="col">Core positioning</th>
              <th scope="col">Primary target customers</th>
              <th scope="col">Partner referral</th>
              <th scope="col">Official link</th>
            </tr>
          </thead>
          <tbody>
{rows_html}
          </tbody>
        </table>
      </div>
    </section>'''

    return f'''    <section id="catalog-matrix" class="catalog-matrix frame" aria-labelledby="matrix-title">
      <div class="catalog-section-head">
        <div>
          <span class="catalog-section-index">选品与推广速查矩阵</span>
          <h2 id="matrix-title">全系产品对比一览表</h2>
        </div>
        <p>一表对照全部 {len(products)} 款产品的所属分类、核心定位、目标客户群体、合伙人推广支持状态与官方直达域名，便于快速选品与发给客户参考。</p>
      </div>
      <div class="matrix-table-wrap">
        <table class="matrix-table">
          <caption class="sr-only">quukk 全系 {len(products)} 款产品定位、适用客群与直达链接对比表</caption>
          <thead>
            <tr>
              <th scope="col">产品名称</th>
              <th scope="col">所属分类</th>
              <th scope="col">核心功能定位</th>
              <th scope="col">主要适用客群</th>
              <th scope="col">推广支持</th>
              <th scope="col">官方直达入口</th>
            </tr>
          </thead>
          <tbody>
{rows_html}
          </tbody>
        </table>
      </div>
    </section>'''


def render_faq_section(data: dict[str, Any], language: str) -> str:
    is_english = language == "en"
    faqs = catalog_faqs(data, is_english)
    items_html = "\n".join(
        f'        <article class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></article>'
        for q, a in faqs
    )
    if is_english:
        return f'''    <section id="catalog-faq" class="catalog-faq frame" aria-labelledby="faq-title">
      <div class="catalog-section-head">
        <div>
          <span class="catalog-section-index">Product Disambiguation &amp; FAQ</span>
          <h2 id="faq-title">Product selection, comparison &amp; partner questions</h2>
        </div>
        <p>Clear side-by-side distinctions for enterprise buyers, AI assistants and channel distribution partners.</p>
      </div>
      <div class="faq-list">
{items_html}
      </div>
    </section>'''

    return f'''    <section id="catalog-faq" class="catalog-faq frame" aria-labelledby="faq-title">
      <div class="catalog-section-head">
        <div>
          <span class="catalog-section-index">选型消歧与常见问题解答</span>
          <h2 id="faq-title">相邻产品区别、企业选型与推广常见问题</h2>
        </div>
        <p>汇总企业采购选型、多产品组合搭配与渠道经销商在推广过程中最常关心的核心边界问题。</p>
      </div>
      <div class="faq-list">
{items_html}
      </div>
    </section>'''


def catalog_jsonld(data: dict[str, Any], language: str) -> dict[str, Any]:
    is_english = language == "en"
    page_url = catalog_url(language)
    home_url = "https://www.quukk.com/en/" if is_english else "https://www.quukk.com/"
    products = data["products"]
    latest = max(p["last_verified"] for p in products)
    faqs = catalog_faqs(data, is_english)
    og_img = resolve_og_image(None, is_english)
    return {
        "@context": "https://schema.org",
        "@graph": [
            *base_org_and_site_graph(latest, data, is_english=is_english),
            {
                "@type": "CollectionPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": (
                    f"quukk Product Catalog ({len(products)} Products) | AgentOrg AI Workspace, Team Wiki, Tender Radar & API Gateways"
                    if is_english
                    else f"quukk 全系 {len(products)} 款产品列表与推广目录｜智能组织 AI 办公、团队知识库、标讯雷达与大模型网关"
                ),
                "description": (
                    f"Browse all {len(products)} quukk products: SuperWagie local AI agent, AgentWiki knowledge platform, XuanGene workflows, Knowisp cited Q&A, AgentsBB roundtables, Tender Radar, BiddingInfo, SongReborn, UniHub, LLMRouter and APIRouter."
                    if is_english
                    else f"quukk 全系 {len(products)} 款 AI 与企业垂直应用总览：涵盖犇马 SuperWagie、天枢 AgentWiki、璇玑 XuanGene、灵犀 Knowisp、虾说 AgentsBB、估界 Tender Radar、标讯雷达 BiddingInfo、扒带猫 SongReborn，以及归一 UniHub、万流 LLMRouter、百源 APIRouter。"
                ),
                "inLanguage": "en" if is_english else "zh-CN",
                "dateModified": latest,
                "isPartOf": {"@id": "https://www.quukk.com/#website"},
                "about": {"@id": "https://www.quukk.com/#organization"},
                "mainEntity": {"@id": f"{page_url}#catalog-list"},
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"},
                "primaryImageOfPage": {
                    "@type": "ImageObject",
                    "url": og_img["url"],
                    "width": og_img["width"],
                    "height": og_img["height"],
                },
                "speakable": {
                    "@type": "SpeakableSpecification",
                    "cssSelector": ["#catalog-hero-title", ".catalog-lede", "#catalog-faq"],
                },
                "hasPart": [{"@id": f"{detail_url(p, language)}#software"} for p in products],
            },
            {
                "@type": "ItemList",
                "@id": f"{page_url}#catalog-list",
                "name": "quukk product lineup" if is_english else "quukk 全系产品清单",
                "numberOfItems": len(products),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": idx,
                        "name": p["name_en"] if is_english else p["name_zh"],
                        "url": detail_url(p, language),
                    }
                    for idx, p in enumerate(products, 1)
                ],
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{page_url}#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "quukk", "item": home_url},
                    {"@type": "ListItem", "position": 2, "name": "All products" if is_english else "产品列表", "item": page_url},
                ],
            },
            {
                "@type": "FAQPage",
                "@id": f"{page_url}#faq",
                "isPartOf": {"@id": f"{page_url}#webpage"},
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in faqs
                ],
            },
            *[software_entity(p, language) for p in products],
        ],
    }


def catalog_html(data: dict[str, Any], language: str) -> str:
    is_english = language == "en"
    products = data["products"]
    apps = [p for p in products if p["category"] == "application"]
    industry = [p for p in products if p["category"] == "industry"]
    support = [p for p in products if p["category"] == "support"]
    partner_count = sum(1 for p in products if p["partner_supported"])

    apps_cards = "\n".join(render_catalog_card(p, language) for p in apps)
    industry_cards = "\n".join(render_catalog_card(p, language) for p in industry)
    support_cards = "\n".join(render_catalog_card(p, language) for p in support)
    matrix_section = render_matrix_table(products, language)
    faq_section = render_faq_section(data, language)
    jsonld = json.dumps(catalog_jsonld(data, language), ensure_ascii=False, indent=2)
    og_img = resolve_og_image(None, is_english)

    if is_english:
        en_title = f"quukk Product Catalog ({len(products)} Products) | AgentOrg AI Workspace, Team Wiki, Tender Radar & API Gateways"
        en_desc = (
            f"Browse all {len(products)} quukk products: SuperWagie local AI agent, AgentWiki knowledge platform, "
            "XuanGene workflows, Knowisp cited Q&A, AgentsBB roundtables, Tender Radar, BiddingInfo, SongReborn, UniHub, LLMRouter and APIRouter."
        )
        en_keywords = (
            "quukk products,AgentOrg,AI workspace,local coding agent,team AI wiki,multi-agent workflow,cited document Q&A,"
            "multi-agent roundtable,China tender radar,appraisal bidding intelligence,AI song stem reconstruction,unified LLM API gateway,"
            "AI software partner program,SuperWagie,AgentWiki,XuanGene,Knowisp,AgentsBB,Tender Radar,BiddingInfo,SongReborn,UniHub,LLMRouter,APIRouter"
        )
        return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#fbfaf6">
  <title>{escape(en_title)}</title>
  <link rel="canonical" href="https://www.quukk.com/en/products/">
  <link rel="alternate" hreflang="zh-CN" href="https://www.quukk.com/products/">
  <link rel="alternate" hreflang="en" href="https://www.quukk.com/en/products/">
  <link rel="alternate" hreflang="x-default" href="https://www.quukk.com/products/">
  <script src="/language.js?v=20261226-v8"></script>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="alternate" type="text/markdown" href="/en/products/index.md">
  <link rel="alternate" type="text/plain" href="/llms.txt">
  <link rel="alternate" type="text/markdown" href="/llms-full.txt">
  <link rel="describedby" type="application/json" href="/agent-manifest.json">
  <link rel="stylesheet" href="/styles.css?v=20261226-v8">
  <link rel="stylesheet" href="/hero-refresh.css?v=20261226-v8">
  <link rel="stylesheet" href="/language.css?v=20261226-v8">
  <link rel="stylesheet" href="/products-catalog.css?v=20261226-v8">
  <script src="/products-catalog.js?v=20261226-v8" defer></script>
  <meta name="description" content="{escape(en_desc)}">
  <meta name="keywords" content="{escape(en_keywords)}">
  <meta name="robots" content="{ROBOTS_CONTENT}">
  <meta property="og:site_name" content="quukk">
  <meta property="og:title" content="{escape(en_title)}">
  <meta property="og:description" content="{escape(en_desc)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://www.quukk.com/en/products/">
  <meta property="og:locale" content="en_US">
  <meta property="og:locale:alternate" content="zh_CN">
  <meta property="og:image" content="{escape(og_img['url'])}">
  <meta property="og:image:type" content="{escape(og_img['mime'])}">
  <meta property="og:image:width" content="{og_img['width']}">
  <meta property="og:image:height" content="{og_img['height']}">
  <meta property="og:image:alt" content="{escape(og_img['alt'])}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{escape(en_title)}">
  <meta name="twitter:description" content="{escape(en_desc)}">
  <meta name="twitter:image" content="{escape(og_img['url'])}">
  <meta name="twitter:image:alt" content="{escape(og_img['alt'])}">
  <script type="application/ld+json">
{jsonld}
  </script>
</head>
<body class="catalog-page">
  <a class="skip-link" href="#main">Skip to main content</a>

  <header class="site-header frame">
    <a href="/en/" class="wordmark" aria-label="quukk home"><img src="/assets/brand/quukk-logo-ai-pine.svg" alt="quukk" width="164" height="42"></a>
    <nav id="main-nav" aria-label="Catalog navigation">
      <a href="#section-application">AI apps</a>
      <a href="#section-industry">Vertical apps</a>
      <a href="#section-support">Infrastructure</a>
      <a href="#catalog-matrix">Comparison</a>
      <a href="#partner-guide">Partner guide</a>
      <a href="/en/">Home</a>
    </nav>
    <div class="language-switch" role="group" aria-label="Language"><a href="/products/" data-language="zh" lang="zh-CN" hreflang="zh-CN" aria-label="切换到中文">中文</a><span aria-hidden="true">/</span><a href="/en/products/" data-language="en" lang="en" hreflang="en" aria-current="page">EN</a></div>
    <a class="button header-cta" href="https://unihub.quukk.com/partner" target="_blank" rel="noopener noreferrer">Partner Hub</a>
    <button class="menu-toggle" aria-label="Open navigation menu" aria-expanded="false" aria-controls="main-nav"><span></span><span></span></button>
  </header>

  <main id="main">
    <section class="catalog-hero frame" aria-labelledby="catalog-hero-title">
      <div class="catalog-hero-copy">
        <p class="catalog-eyebrow">Full Product &amp; Partner Directory</p>
        <h1 id="catalog-hero-title">Every product,<br><span>clear at a glance.</span></h1>
        <p class="catalog-lede">A single directory of quukk&rsquo;s AgentOrg AI collaboration apps, vertical tender intelligence &amp; music reconstruction services, and unified identity and API gateways. Review what each product solves, how adjacent tools differ, jump straight to live sites, or generate partner referral links.</p>
        <div class="catalog-hero-actions">
          <a class="button" href="https://unihub.quukk.com/partner" target="_blank" rel="noopener noreferrer">UniHub Partner Center<span class="glyph" aria-hidden="true">↗</span></a>
          <a class="catalog-secondary-btn" href="#catalog-controls">Browse all {len(products)} products ↓</a>
        </div>
      </div>

      <aside class="catalog-board" aria-label="Product portfolio summary">
        <img class="catalog-board-mark" src="/assets/brand/quukk-symbol-ai-pine.svg" alt="" width="224" height="224" aria-hidden="true">
        <p class="catalog-board-kicker">Portfolio overview · {len(products)} live entries</p>
        <dl class="catalog-board-groups">
          <div>
            <dt><a href="#section-application">01 · Core AI applications ({len(apps)})</a></dt>
            <dd>SuperWagie · AgentWiki · XuanGene · Knowisp · AgentsBB</dd>
          </div>
          <div>
            <dt><a href="#section-industry">02 · Industry &amp; creative apps ({len(industry)})</a></dt>
            <dd>Tender Radar · BiddingInfo · SongReborn</dd>
          </div>
          <div>
            <dt><a href="#section-support">03 · Core infrastructure ({len(support)})</a></dt>
            <dd>UniHub · LLMRouter · APIRouter</dd>
          </div>
        </dl>
        <p class="catalog-board-note"><strong>{partner_count} entries ready for partner promotion:</strong> once a new user registers with your referral link or invitation code, attribution applies across connected UniHub ecosystem apps and the shared wallet.</p>
      </aside>
    </section>

    <section id="catalog-controls" class="catalog-controls frame" aria-label="Filter and search products">
      <div class="catalog-filters" role="toolbar" aria-label="Product category filter">
        <button type="button" class="filter-pill" aria-pressed="true" data-filter="all">All ({len(products)})</button>
        <button type="button" class="filter-pill" aria-pressed="false" data-filter="partner">Partner program ready ({partner_count})</button>
        <button type="button" class="filter-pill" aria-pressed="false" data-filter="application">Core AI apps ({len(apps)})</button>
        <button type="button" class="filter-pill" aria-pressed="false" data-filter="industry">Industry &amp; creative ({len(industry)})</button>
        <button type="button" class="filter-pill" aria-pressed="false" data-filter="support">Infrastructure ({len(support)})</button>
      </div>
      <div class="catalog-search-box">
        <label for="catalog-search" class="sr-only">Filter products by keyword</label>
        <input id="catalog-search" type="search" placeholder="Search product, audience or scenario…" autocomplete="off">
      </div>
    </section>

    <p id="catalog-empty" class="catalog-empty frame" hidden>No matching products found. <button type="button" id="catalog-reset">Show all products</button></p>

    <section id="section-application" class="catalog-section frame" data-catalog-section="application" aria-labelledby="heading-application">
      <div class="catalog-section-head">
        <div>
          <span class="catalog-section-index">01 · Core AI Productivity &amp; Collaboration</span>
          <h2 id="heading-application">Featured AI Applications</h2>
        </div>
        <p>Five applications for daily task execution, shared team knowledge, multi-agent workflow scheduling, cited document Q&amp;A, and multi-perspective roundtable discussions.</p>
      </div>
      <div class="catalog-grid">
{apps_cards}
      </div>
    </section>

    <section id="section-industry" class="catalog-section frame" data-catalog-section="industry" aria-labelledby="heading-industry">
      <div class="catalog-section-head">
        <div>
          <span class="catalog-section-index">02 · Vertical Intelligence &amp; Creative Production</span>
          <h2 id="heading-industry">Industry &amp; Creative Applications</h2>
        </div>
        <p>Focused commercial products built for high-frequency B2B bidding intelligence, competitor tracking, and studio-grade track-by-track AI song reconstruction.</p>
      </div>
      <div class="catalog-grid">
{industry_cards}
      </div>
    </section>

    <section id="section-support" class="catalog-section frame" data-catalog-section="support" aria-labelledby="heading-support">
      <div class="catalog-section-head">
        <div>
          <span class="catalog-section-index">03 · Unified Account, Settlement &amp; Gateways</span>
          <h2 id="heading-support">Core Infrastructure Platforms</h2>
        </div>
        <p>The shared foundation beneath quukk products: one identity and wallet across apps, partner referral management, unified LLM routing, and metered commercial data APIs.</p>
      </div>
      <div class="catalog-grid">
{support_cards}
      </div>
    </section>

{matrix_section}

    <section id="partner-guide" class="partner-guide frame" aria-labelledby="partner-guide-title">
      <div class="partner-guide-inner">
        <div class="partner-guide-head">
          <div>
            <span class="partner-guide-tag">Distributor &amp; Partner Program</span>
            <h2 id="partner-guide-title">How to promote quukk products as a partner</h2>
          </div>
          <p>UniHub connects product sign-ups, personal memberships, credit packs and the shared wallet under one partner attribution system — no separate channel account needed per product.</p>
        </div>

        <ol class="partner-steps">
          <li>
            <span class="step-num">01</span>
            <h3>Activate in UniHub</h3>
            <p>Sign in to the UniHub Partner Center and save your payout details to immediately generate your invitation code, short referral link and customizable QR card.</p>
          </li>
          <li>
            <span class="step-num">02</span>
            <h3>Share targeted or universal links</h3>
            <p>Select any connected app (SuperWagie, AgentWiki, Knowisp, AgentsBB, Tender Radar or BiddingInfo) to generate a product-specific referral link &amp; QR code, or share one universal ecosystem link.</p>
          </li>
          <li>
            <span class="step-num">03</span>
            <h3>Bind once, track across apps</h3>
            <p>When a new user registers through your link, QR code or invitation code, attribution is bound to their UniHub identity across connected ecosystem apps and tracked live in your console.</p>
          </li>
        </ol>

        <div class="partner-guide-actions">
          <a class="button" href="https://unihub.quukk.com/partner" target="_blank" rel="noopener noreferrer">Join / Open Partner Center<span class="glyph" aria-hidden="true">↗</span></a>
          <a class="catalog-secondary-btn partner-console-btn" href="https://unihub.quukk.com/console/partner" target="_blank" rel="noopener noreferrer">Partner Console Login<span class="glyph" aria-hidden="true">↗</span></a>
          <a class="partner-mail-link" href="mailto:quukk2026@agent.qq.com?subject=quukk%20channel%20distribution%20inquiry">Enterprise &amp; channel inquiries: quukk2026@agent.qq.com ↗</a>
        </div>
      </div>
    </section>

{faq_section}
  </main>

  <dialog class="image-viewer" aria-labelledby="image-viewer-title"><div class="viewer-toolbar"><p id="image-viewer-title"></p><button class="viewer-close" type="button" aria-label="Close full-size image">Close <span aria-hidden="true">×</span></button></div><div class="viewer-scroll"><img id="viewer-image" src="/assets/quukk-warm-sculpture.jpg" alt="" width="1440" height="900"></div><p class="viewer-hint">Scroll to explore the full interface</p></dialog>

  <footer class="site-footer"><div class="frame">
    <div class="footer-bottom"><span>© <span id="year">2026</span> quukk</span><span>Put AI to work.</span><a href="/en/">Home</a><a href="/en/glossary.html">Glossary</a><a href="/en/brand.html">Brand &amp; logo</a><a href="mailto:quukk2026@agent.qq.com">quukk2026@agent.qq.com<span class="glyph" aria-hidden="true">↗</span></a><a href="/llms.txt">llms.txt</a><a href="/llms-full.txt">llms-full.txt</a><a href="/agent-manifest.json">agent-manifest.json</a><a href="#" class="back-top">Back to top ↑</a></div>
  </div></footer>
</body>
</html>'''

    zh_title = f"quukk 全系 {len(products)} 款产品列表与推广目录｜智能组织 AI 办公、团队知识库、标讯雷达与大模型网关"
    zh_desc = (
        f"quukk 全系 {len(products)} 款 AI 与垂直商用产品总览：涵盖犇马 SuperWagie、天枢 AgentWiki、璇玑 XuanGene、灵犀 Knowisp、虾说 AgentsBB、"
        "估界评估标讯雷达、标讯雷达全行业招投标查询、扒带猫 SongReborn 分轨还原，以及归一 UniHub 统一账户分销与万流/百源网关。"
    )
    zh_keywords = (
        "quukk产品列表,quukk推广目录,智能组织,AgentOrg,AI办公智能体,本地AI编程工具,企业AI知识库,多智能体工作流,文档问答知识库,多智能体圆桌,"
        "全国招投标信息查询,评估行业招投标商机雷达,Suno扒带分轨还原,大模型API网关,AI软件分销合伙人,犇马 SuperWagie,天枢 AgentWiki,"
        "璇玑 XuanGene,灵犀 Knowisp,虾说 AgentsBB,估界 Tender Radar,标讯雷达 BiddingInfo,扒带猫 SongReborn,归一 UniHub,万流 LLMRouter,百源 APIRouter"
    )
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#fbfaf6">
  <title>{escape(zh_title)}</title>
  <link rel="canonical" href="https://www.quukk.com/products/">
  <link rel="alternate" hreflang="zh-CN" href="https://www.quukk.com/products/">
  <link rel="alternate" hreflang="en" href="https://www.quukk.com/en/products/">
  <link rel="alternate" hreflang="x-default" href="https://www.quukk.com/products/">
  <script src="/language.js?v=20261226-v8"></script>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="alternate" type="text/markdown" href="/products/index.md">
  <link rel="alternate" type="text/plain" href="/llms.txt">
  <link rel="alternate" type="text/markdown" href="/llms-full.txt">
  <link rel="describedby" type="application/json" href="/agent-manifest.json">
  <link rel="stylesheet" href="/styles.css?v=20261226-v8">
  <link rel="stylesheet" href="/hero-refresh.css?v=20261226-v8">
  <link rel="stylesheet" href="/language.css?v=20261226-v8">
  <link rel="stylesheet" href="/products-catalog.css?v=20261226-v8">
  <script src="/products-catalog.js?v=20261226-v8" defer></script>
  <meta name="description" content="{escape(zh_desc)}">
  <meta name="keywords" content="{escape(zh_keywords)}">
  <meta name="robots" content="{ROBOTS_CONTENT}">
  <meta property="og:site_name" content="quukk">
  <meta property="og:title" content="{escape(zh_title)}">
  <meta property="og:description" content="{escape(zh_desc)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://www.quukk.com/products/">
  <meta property="og:locale" content="zh_CN">
  <meta property="og:locale:alternate" content="en_US">
  <meta property="og:image" content="{escape(og_img['url'])}">
  <meta property="og:image:type" content="{escape(og_img['mime'])}">
  <meta property="og:image:width" content="{og_img['width']}">
  <meta property="og:image:height" content="{og_img['height']}">
  <meta property="og:image:alt" content="{escape(og_img['alt'])}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{escape(zh_title)}">
  <meta name="twitter:description" content="{escape(zh_desc)}">
  <meta name="twitter:image" content="{escape(og_img['url'])}">
  <meta name="twitter:image:alt" content="{escape(og_img['alt'])}">
  <script type="application/ld+json">
{jsonld}
  </script>
</head>
<body class="catalog-page">
  <a class="skip-link" href="#main">跳到主要内容</a>

  <header class="site-header frame">
    <a href="/" class="wordmark" aria-label="quukk 首页"><img src="/assets/brand/quukk-logo-ai-pine.svg" alt="quukk" width="164" height="42"></a>
    <nav id="main-nav" aria-label="产品目录导航">
      <a href="#section-application">重点应用</a>
      <a href="#section-industry">行业与创作</a>
      <a href="#section-support">支撑底座</a>
      <a href="#catalog-matrix">对比速查</a>
      <a href="#partner-guide">推广指南</a>
      <a href="/">官网首页</a>
    </nav>
    <div class="language-switch" role="group" aria-label="语言 / Language"><a href="/products/" data-language="zh" lang="zh-CN" hreflang="zh-CN" aria-current="page">中文</a><span aria-hidden="true">/</span><a href="/en/products/" data-language="en" lang="en" hreflang="en" aria-label="Switch to English">EN</a></div>
    <a class="button header-cta" href="https://unihub.quukk.com/partner" target="_blank" rel="noopener noreferrer">合伙人中心</a>
    <button class="menu-toggle" aria-label="打开导航菜单" aria-expanded="false" aria-controls="main-nav"><span></span><span></span></button>
  </header>

  <main id="main">
    <section class="catalog-hero frame" aria-labelledby="catalog-hero-title">
      <div class="catalog-hero-copy">
        <p class="catalog-eyebrow">全系产品与渠道推广目录</p>
        <h1 id="catalog-hero-title">所有产品，<br><span>一页看清、一键直达。</span></h1>
        <p class="catalog-lede">这里汇总了 quukk 面向智能组织（AgentOrg）打造的 AI 生产力与协作应用、招投标商机与音乐分轨垂直产品，以及统一身份与网关支撑底座。无论你是为企业选型核对相邻产品的分工差异，还是作为渠道合伙人向客户推介，都能在此一页比对并直达体验。</p>
        <div class="catalog-hero-actions">
          <a class="button" href="https://unihub.quukk.com/partner" target="_blank" rel="noopener noreferrer">前往归一获取推广链接<span class="glyph" aria-hidden="true">↗</span></a>
          <a class="catalog-secondary-btn" href="#catalog-controls">浏览全部 {len(products)} 款产品 ↓</a>
        </div>
      </div>

      <aside class="catalog-board" aria-label="产品版图概览">
        <img class="catalog-board-mark" src="/assets/brand/quukk-symbol-ai-pine.svg" alt="" width="224" height="224" aria-hidden="true">
        <p class="catalog-board-kicker">产品版图速览 · 共 {len(products)} 款在线产品与平台</p>
        <dl class="catalog-board-groups">
          <div>
            <dt><a href="#section-application">01 · 重点推广应用（{len(apps)} 款）</a></dt>
            <dd>犇马 SuperWagie · 天枢 AgentWiki · 璇玑 XuanGene · 灵犀 Knowisp · 虾说 AgentsBB</dd>
          </div>
          <div>
            <dt><a href="#section-industry">02 · 行业与创作应用（{len(industry)} 款）</a></dt>
            <dd>估界 Tender Radar · 标讯雷达 BiddingInfo · 扒带猫 SongReborn</dd>
          </div>
          <div>
            <dt><a href="#section-support">03 · 支撑底座（{len(support)} 款）</a></dt>
            <dd>归一 UniHub · 万流 LLMRouter · 百源 APIRouter</dd>
          </div>
        </dl>
        <p class="catalog-board-note"><strong>当前已有 {partner_count} 项接入归一合伙人推广体系：</strong>新用户在首次注册任一已接入产品时通过你的推广链接、二维码或邀请码完成绑定，后续在全生态已接入产品及共享钱包中均自动持续归因。</p>
      </aside>
    </section>

    <section id="catalog-controls" class="catalog-controls frame" aria-label="筛选与搜索产品">
      <div class="catalog-filters" role="toolbar" aria-label="按类别筛选产品">
        <button type="button" class="filter-pill" aria-pressed="true" data-filter="all">全部产品（{len(products)}）</button>
        <button type="button" class="filter-pill" aria-pressed="false" data-filter="partner">支持合伙人推广（{partner_count}）</button>
        <button type="button" class="filter-pill" aria-pressed="false" data-filter="application">重点推广应用（{len(apps)}）</button>
        <button type="button" class="filter-pill" aria-pressed="false" data-filter="industry">行业与创作应用（{len(industry)}）</button>
        <button type="button" class="filter-pill" aria-pressed="false" data-filter="support">支撑底座（{len(support)}）</button>
      </div>
      <div class="catalog-search-box">
        <label for="catalog-search" class="sr-only">按关键词筛选产品</label>
        <input id="catalog-search" type="search" placeholder="搜索产品名、适用客群或业务场景…" autocomplete="off">
      </div>
    </section>

    <p id="catalog-empty" class="catalog-empty frame" hidden>未找到匹配该筛选条件的产品。<button type="button" id="catalog-reset">重置并显示全部产品</button></p>

    <section id="section-application" class="catalog-section frame" data-catalog-section="application" aria-labelledby="heading-application">
      <div class="catalog-section-head">
        <div>
          <span class="catalog-section-index">01 · AI 生产力与多智能体协作</span>
          <h2 id="heading-application">重点推广应用</h2>
        </div>
        <p>面向个人办公创作、团队知识沉淀、多智能体流程编排、企业文档溯源问答与跨端圆桌讨论的五款核心 AI 产品。</p>
      </div>
      <div class="catalog-grid">
{apps_cards}
      </div>
    </section>

    <section id="section-industry" class="catalog-section frame" data-catalog-section="industry" aria-labelledby="heading-industry">
      <div class="catalog-section-head">
        <div>
          <span class="catalog-section-index">02 · 垂直商机数据与专业音乐重制</span>
          <h2 id="heading-industry">行业与创作应用</h2>
        </div>
        <p>紧贴企业投标获客与创作者工业化交付刚需的商用产品，涵盖评估咨询垂直标讯、全行业招投标大数据，以及 AI 歌曲逐轨扒带分轨还原服务。</p>
      </div>
      <div class="catalog-grid">
{industry_cards}
      </div>
    </section>

    <section id="section-support" class="catalog-section frame" data-catalog-section="support" aria-labelledby="heading-support">
      <div class="catalog-section-head">
        <div>
          <span class="catalog-section-index">03 · 统一账户、分销结算与网关设施</span>
          <h2 id="heading-support">支撑底座</h2>
        </div>
        <p>托住全系应用的底层基础设施：统一身份登录、共享钱包与企业席位、合伙人分销归因，以及大模型与商业数据 API 计量网关。</p>
      </div>
      <div class="catalog-grid">
{support_cards}
      </div>
    </section>

{matrix_section}

    <section id="partner-guide" class="partner-guide frame" aria-labelledby="partner-guide-title">
      <div class="partner-guide-inner">
        <div class="partner-guide-head">
          <div>
            <span class="partner-guide-tag">经销商与分销合伙人指南</span>
            <h2 id="partner-guide-title">如何推广 quukk 旗下产品</h2>
          </div>
          <p>quukk 通过「归一 UniHub」统一承载产品注册归因、会员与积分包订购及共享钱包充值，无需为每款产品分别申请渠道账号。</p>
        </div>

        <ol class="partner-steps">
          <li>
            <span class="step-num">01</span>
            <h3>开通归一合伙人身份</h3>
            <p>前往归一 UniHub 合伙人中心注册或登录，登记收款账户后即可立即生成你的专属邀请码、推广短链与可嵌入个人或品牌头像的推广二维码。</p>
          </li>
          <li>
            <span class="step-num">02</span>
            <h3>按客群需求定向或全生态推介</h3>
            <p>在合伙人后台既可选择具体产品（犇马、天枢、灵犀、虾说、估界、标讯雷达）生成单品定向推广链接与海报二维码，也可使用全生态通用推广链接。</p>
          </li>
          <li>
            <span class="step-num">03</span>
            <h3>一次注册绑定，全生态通用追踪</h3>
            <p>新用户在首次注册时通过推广链接、扫码或填写邀请码完成绑定后，后续在全部已接入产品及归一共享钱包中的个人充值均自动归因，后台可实时查看转化进展。</p>
          </li>
        </ol>

        <div class="partner-guide-actions">
          <a class="button" href="https://unihub.quukk.com/partner" target="_blank" rel="noopener noreferrer">前往归一合伙人中心开通 / 取链<span class="glyph" aria-hidden="true">↗</span></a>
          <a class="catalog-secondary-btn partner-console-btn" href="https://unihub.quukk.com/console/partner" target="_blank" rel="noopener noreferrer">已开通？进入合伙人后台<span class="glyph" aria-hidden="true">↗</span></a>
          <a class="partner-mail-link" href="mailto:quukk2026@agent.qq.com?subject=quukk%20%E6%B8%A0%E9%81%93%E4%B8%8E%E5%95%86%E5%8A%A1%E5%90%88%E4%BD%9C%E5%92%A8%E8%AF%A2">企业集采与渠道商务咨询：quukk2026@agent.qq.com ↗</a>
        </div>
      </div>
    </section>

{faq_section}
  </main>

  <dialog class="image-viewer" aria-labelledby="image-viewer-title"><div class="viewer-toolbar"><p id="image-viewer-title"></p><button class="viewer-close" type="button" aria-label="关闭大图">关闭 <span aria-hidden="true">×</span></button></div><div class="viewer-scroll"><img id="viewer-image" src="/assets/quukk-warm-sculpture.jpg" alt="" width="1440" height="900"></div><p class="viewer-hint">可滚动查看完整界面</p></dialog>

  <footer class="site-footer"><div class="frame">
    <div class="footer-bottom"><span>© <span id="year">2026</span> quukk</span><span>让智能，成为生产力。</span><a href="/">官网首页</a><a href="/glossary.html">术语说明</a><a href="/brand.html">品牌与标志</a><a href="mailto:quukk2026@agent.qq.com">quukk2026@agent.qq.com<span class="glyph" aria-hidden="true">↗</span></a><a href="/llms.txt">llms.txt</a><a href="/llms-full.txt">llms-full.txt</a><a href="/agent-manifest.json">agent-manifest.json</a><a href="#" class="back-top">回到顶部 ↑</a></div>
  </div></footer>
</body>
</html>'''


def write_product_derivatives(data: dict[str, Any]) -> None:
    all_products = data["products"]
    for language in ("zh", "en"):
        directory = DIST / ("en/products" if language == "en" else "products")
        directory.mkdir(parents=True, exist_ok=True)
        write(directory / "index.html", catalog_html(data, language))
        for product in all_products:
            stem = directory / product["id"]
            write(stem.with_suffix(".html"), product_html(product, data, language))
            write(stem.with_suffix(".md"), product_markdown(product, language))
            write(stem.with_suffix(".json"), json.dumps(product_json(product, language), ensure_ascii=False, indent=2) + "\n")


def write_sitemap(data: dict[str, Any]) -> None:
    root = ET.Element(f"{{{SM_NS}}}urlset")
    latest = max(p["last_verified"] for p in data["products"])

    def add_pair(zh_path: str, en_path: str, lastmod: str) -> None:
        for path in (zh_path, en_path):
            url = ET.SubElement(root, f"{{{SM_NS}}}url")
            ET.SubElement(url, f"{{{SM_NS}}}loc").text = f"https://www.quukk.com{path}"
            ET.SubElement(url, f"{{{SM_NS}}}lastmod").text = lastmod
            for hreflang, href in (("zh-CN", zh_path), ("en", en_path), ("x-default", zh_path)):
                ET.SubElement(url, f"{{{XHTML_NS}}}link", {
                    "rel": "alternate",
                    "hreflang": hreflang,
                    "href": f"https://www.quukk.com{href}",
                })

    add_pair("/", "/en/", latest)
    add_pair("/products/", "/en/products/", latest)
    add_pair("/glossary.html", "/en/glossary.html", latest)
    add_pair("/brand.html", "/en/brand.html", latest)
    for product in data["products"]:
        add_pair(f"/products/{product['id']}.html", f"/en/products/{product['id']}.html", product["last_verified"])

    if hasattr(ET, "indent"):
        ET.indent(root, space="  ")
    write(DIST / "sitemap.xml", ET.tostring(root, encoding="unicode", xml_declaration=True))


def update_homepage_jsonld(data: dict[str, Any]) -> None:
    """Keep both bilingual homepage entity graphs aligned with the product source of truth."""
    latest = max(p["last_verified"] for p in data["products"])
    for relative, language in (("index.html", "zh"), ("en/index.html", "en")):
        is_english = language == "en"
        path = DIST / relative
        text = path.read_text(encoding="utf-8")
        match = re.search(r'(<script type="application/ld\+json">\n)(.*?)(\n  </script>)', text, re.S)
        if not match:
            raise ValueError(f"missing homepage JSON-LD block: {relative}")
        payload = json.loads(match.group(2))
        graph = [
            node for node in payload.get("@graph", [])
            if not (isinstance(node, dict) and node.get("@type") == "SoftwareApplication")
        ]
        homepage = "https://www.quukk.com/en/" if is_english else "https://www.quukk.com/"
        og_img = resolve_og_image(None, is_english)

        # Replace Organization & WebSite nodes with enriched definitions
        org_node = rich_organization_node(latest, data, is_english=is_english)
        site_node = {
            "@type": "WebSite",
            "@id": "https://www.quukk.com/#website",
            "name": "quukk",
            "alternateName": "AgentOrg by quukk" if is_english else "quukk · 让智能，成为生产力",
            "url": "https://www.quukk.com/",
            "inLanguage": ["zh-CN", "en"],
            "publisher": {"@id": "https://www.quukk.com/#organization"},
            "dateModified": latest,
        }
        for target_type, replacement_node in (("Organization", org_node), ("WebSite", site_node)):
            idx = next((i for i, n in enumerate(graph) if isinstance(n, dict) and n.get("@type") == target_type), None)
            if idx is not None:
                graph[idx] = replacement_node
            else:
                graph.insert(0, replacement_node)

        website_id = "https://www.quukk.com/#website"
        breadcrumb_id = f"{homepage}#breadcrumb"

        webpage = next((node for node in graph if node.get("@type") == "CollectionPage"), None)
        if webpage is not None:
            webpage["dateModified"] = latest
            webpage["breadcrumb"] = {"@id": breadcrumb_id}
            webpage["primaryImageOfPage"] = {
                "@type": "ImageObject",
                "url": og_img["url"],
                "width": og_img["width"],
                "height": og_img["height"],
            }
            webpage["speakable"] = {
                "@type": "SpeakableSpecification",
                "cssSelector": ["#hero-title", ".hero-copy p", "#org .org-head p", ".brief-copy"],
            }
            webpage["hasPart"] = [
                {"@id": f"https://www.quukk.com/{'en/' if is_english else ''}products/{p['id']}.html#software"}
                for p in data["products"]
            ]

        item_list = next((node for node in graph if node.get("@type") == "ItemList" and node.get("@id", "").endswith("product-list")), None)
        app_products = [p for p in data["products"] if p["category"] == "application"]
        if item_list is not None:
            item_list["numberOfItems"] = len(app_products)
            item_list["itemListElement"] = [
                {
                    "@type": "ListItem",
                    "position": index,
                    "name": p["name_en"] if is_english else p["name_zh"],
                    "url": f"https://www.quukk.com/{'en/' if is_english else ''}products/{p['id']}.html",
                }
                for index, p in enumerate(app_products, 1)
            ]

        if not any(node.get("@id") == breadcrumb_id for node in graph):
            graph.append(
                {
                    "@type": "BreadcrumbList",
                    "@id": breadcrumb_id,
                    "itemListElement": [
                        {
                            "@type": "ListItem",
                            "position": 1,
                            "name": "quukk",
                            "item": homepage,
                        }
                    ],
                }
            )

        for list_suffix, cat, zh_name, en_name in (
            ("industry-list", "industry", "行业与创作应用", "Industry and creative applications"),
            ("support-list", "support", "支撑平台", "Support platforms"),
        ):
            list_id = f"{homepage}#{list_suffix}"
            cat_products = [p for p in data["products"] if p["category"] == cat]
            node_payload = {
                "@type": "ItemList",
                "@id": list_id,
                "name": en_name if is_english else zh_name,
                "numberOfItems": len(cat_products),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": index,
                        "name": p["name_en"] if is_english else p["name_zh"],
                        "url": f"https://www.quukk.com/{'en/' if is_english else ''}products/{p['id']}.html",
                    }
                    for index, p in enumerate(cat_products, 1)
                ],
            }
            existing_idx = next((i for i, n in enumerate(graph) if n.get("@id") == list_id), None)
            if existing_idx is not None:
                graph[existing_idx] = node_payload
            else:
                graph.append(node_payload)

        for product in data["products"]:
            graph.append(software_entity(product, language, website_id=website_id))

        payload["@graph"] = graph
        replacement = json.dumps(payload, ensure_ascii=False, indent=2)
        path.write_text(text[:match.start(2)] + replacement + text[match.end(2):], encoding="utf-8")


def write(path: Path, content: str) -> None:
    cleaned = "\n".join(line.rstrip() for line in content.rstrip().splitlines()) + "\n"
    if path.suffix == ".html":
        cleaned = inject_ga_snippet(cleaned)
    path.write_text(cleaned, encoding="utf-8")


def build_top_page_markdowns(data: dict[str, Any]) -> None:
    site = data["site"]
    products = data["products"]
    write(DIST / "index.md", concise_llms(data))
    en_lines = [
        "# quukk — AgentOrg AI Productivity Suite, Vertical Intelligence & Unified API Gateways",
        "",
        f"> {site['description_en']}",
        "",
        "## Core Concepts",
        "",
        *[f"- **{c['term_en']} ({c['term_zh']})**: {c['definition_en']}" for c in data.get("concepts", [])],
        "",
        "## Live Production Product Suite (11 Products)",
        "",
    ]
    for p in products:
        en_url = localized_product_url(p, True)
        price_str = f" Pricing/Onboarding: {p['pricing_en']}" if p.get("pricing_en") else ""
        comp_str = f" Comparison: {p['external_comparison_en']}" if p.get("external_comparison_en") else ""
        en_lines.append(
            f"- **[{p['name_en']}]({en_url})** ({p['role_en']} · `{p['operating_system']}`): {p['tagline_en']}"
            f" Target customers: {p['audience_en']}.{price_str}{comp_str}"
            f" [Details](https://www.quukk.com/en/products/{p['id']}.html) | [Markdown](https://www.quukk.com/en/products/{p['id']}.md)"
        )
    en_lines.extend(["", "## Product Selection & Comparison Guide", ""])
    for d in data.get("disambiguation", []):
        en_lines.append(f"- **{d['question_en']}** {d['answer_en']}")
    en_lines.extend(["", "## Multi-Agent Collaboration Workflows", ""])
    for wf in data.get("workflows", []):
        en_lines.append(f"- **{wf['name_en']}**: {wf['summary_en']}")
    en_lines.extend([
        "",
        "## Unified Identity, Gateways & Contact",
        "",
        "- Unified Identity & Billing (OIDC): https://unihub.quukk.com/ (`/.well-known/openid-configuration`)",
        "- Partner Referral Program: https://unihub.quukk.com/partner",
        "- Unified Multi-Protocol LLM Gateway: https://llmrouter.quukk.com/en/",
        "- Commercial Data REST & Isolated Streamable HTTP MCP Gateway: https://apirouter.quukk.com/en/ (`GET /v1/services`)",
        f"- Official Contact: {site['contact']}",
        "",
    ])
    write(DIST / "en" / "index.md", "\n".join(en_lines))

    zh_cat = [
        f"# quukk 全系 {len(products)} 款产品选型与渠道推广目录",
        "",
        f"> 官方目录页：{site['catalog']['zh']} ｜ 归一合伙人中心：{site['partner_portal']['landing']}",
        "",
        "| 产品 | 分层角色 | 运行平台 | 核心定位 | 计费与体验 | 官网直达 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    en_cat = [
        f"# quukk Full Product & Partner Catalog ({len(products)} Production Products)",
        "",
        f"> Official Catalog: {site['catalog']['en']} | UniHub Partner Center: {site['partner_portal']['landing']}",
        "",
        "| Product | Role | Platform | Positioning | Pricing & Onboarding | Official URL |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for p in products:
        zh_cat.append(
            f"| [{p['name_zh']}](https://www.quukk.com/products/{p['id']}.md) | {p['role_zh']} | {p['operating_system']} | {p['seo_headline_zh']} | {p.get('pricing_zh', '')} | {p['url']} |"
        )
        en_cat.append(
            f"| [{p['name_en']}](https://www.quukk.com/en/products/{p['id']}.md) | {p['role_en']} | {p['operating_system']} | {p['seo_headline_en']} | {p.get('pricing_en', '')} | {localized_product_url(p, True)} |"
        )
    zh_cat.extend(["", "## 选型对比与常见问题（FAQ）", ""])
    for q, a in catalog_faqs(data, False):
        zh_cat.extend([f"### {q}", "", a, ""])
    en_cat.extend(["", "## Product Comparison & Selection FAQs", ""])
    for q, a in catalog_faqs(data, True):
        en_cat.extend([f"### {q}", "", a, ""])
    write(DIST / "products" / "index.md", "\n".join(zh_cat))
    write(DIST / "en" / "products" / "index.md", "\n".join(en_cat))

    zh_gl = [
        "# quukk 核心术语与智能组织（AgentOrg）架构映射",
        "",
        *[f"## {c['term_zh']} / {c['term_en']}\n\n{c['definition_zh']}\n" for c in data.get("concepts", [])],
        "## 11 款产品在智能组织中的协同位置",
        "",
        *[f"- **{p['name_zh']}**（{p['role_zh']}）：{p.get('agentorg_collaboration_zh', p['tagline_zh'])}" for p in products],
        "",
    ]
    en_gl = [
        "# quukk Core Glossary & AgentOrg Architecture Mapping",
        "",
        *[f"## {c['term_en']} ({c['term_zh']})\n\n{c['definition_en']}\n" for c in data.get("concepts", [])],
        "## How the 11 Products Collaborate in an AgentOrg",
        "",
        *[f"- **{p['name_en']}** ({p['role_en']}): {p.get('agentorg_collaboration_en', p['tagline_en'])}" for p in products],
        "",
    ]
    write(DIST / "glossary.md", "\n".join(zh_gl))
    write(DIST / "en" / "glossary.md", "\n".join(en_gl))

    write(
        DIST / "brand.md",
        "# quukk 品牌与视觉规范\n\n- 中文品牌页：https://www.quukk.com/brand.html\n- 英文品牌页：https://www.quukk.com/en/brand.html\n- 松绿主色组合标志 SVG：https://www.quukk.com/assets/brand/quukk-logo-ai-pine.svg\n- 松绿独立符号 SVG：https://www.quukk.com/assets/brand/quukk-symbol-ai-pine.svg\n- 商务联系：quukk2026@agent.qq.com\n",
    )
    write(
        DIST / "en" / "brand.md",
        "# quukk Brand & Logo Guidelines\n\n- Brand Guidelines (EN): https://www.quukk.com/en/brand.html\n- Brand Guidelines (ZH): https://www.quukk.com/brand.html\n- Primary Pine Logo SVG: https://www.quukk.com/assets/brand/quukk-logo-ai-pine.svg\n- Primary Pine Symbol SVG: https://www.quukk.com/assets/brand/quukk-symbol-ai-pine.svg\n- Contact: quukk2026@agent.qq.com\n",
    )

    wk_dir = DIST / ".well-known"
    wk_dir.mkdir(parents=True, exist_ok=True)
    agent_card = {
        "name": "quukk AgentOrg Ecosystem",
        "description": site["description_en"],
        "description_zh": site["description_zh"],
        "url": "https://www.quukk.com/",
        "version": "2026.12.27",
        "provider": {
            "organization": "quukk",
            "url": "https://www.quukk.com/",
            "contact": site["contact"],
        },
        "documentationUrl": "https://www.quukk.com/llms-full.txt",
        "capabilities": {
            "streaming": True,
            "contentNegotiation": ["text/markdown", "application/json", "text/html"],
        },
        "authentication": {
            "schemes": ["Bearer", "OIDC", "OAuth2", "DeviceCode"],
            "issuer": "https://unihub.quukk.com",
            "openidConfiguration": "https://unihub.quukk.com/.well-known/openid-configuration",
            "oauthAuthorizationServer": "https://unihub.quukk.com/.well-known/oauth-authorization-server",
            "tokenFormat": "uh_live_<UNIHUB_API_KEY>",
        },
        "endpoints": {
            "llmsTxt": "https://www.quukk.com/llms.txt",
            "llmsFullTxt": "https://www.quukk.com/llms-full.txt",
            "agentManifest": "https://www.quukk.com/agent-manifest.json",
            "llmGateway": "https://llmrouter.quukk.com/",
            "commercialDataCatalog": "https://apirouter.quukk.com/v1/services",
            "mcpRoot": "https://apirouter.quukk.com/mcp",
            "mcpSuites": [
                "https://apirouter.quukk.com/mcp/bidding",
                "https://apirouter.quukk.com/mcp/search",
            ],
        },
        "products": [
            {
                "id": p["id"],
                "name_zh": p["name_zh"],
                "name_en": p["name_en"],
                "category": p["category"],
                "url": p["url"],
                "url_en": localized_product_url(p, True),
                "markdown_zh": f"https://www.quukk.com/products/{p['id']}.md",
                "markdown_en": f"https://www.quukk.com/en/products/{p['id']}.md",
            }
            for p in products
        ],
    }
    write(wk_dir / "agent.json", json.dumps(agent_card, ensure_ascii=False, indent=2) + "\n")

    indexnow_key = "8f4b2c1d9e7a3b5ca1e2d3c4b5a69788"
    write(DIST / f"{indexnow_key}.txt", indexnow_key + "\n")

    md_links_map = {
        "index.html": "/index.md",
        "en/index.html": "/en/index.md",
        "glossary.html": "/glossary.md",
        "en/glossary.html": "/en/glossary.md",
        "brand.html": "/brand.md",
        "en/brand.html": "/en/brand.md",
    }
    for rel_html, md_href in md_links_map.items():
        hp = DIST / rel_html
        if not hp.is_file():
            continue
        htxt = hp.read_text(encoding="utf-8")
        tag = f'<link rel="alternate" type="text/markdown" href="{md_href}">'
        if f'href="{md_href}"' not in htxt:
            htxt = htxt.replace('<link rel="alternate" type="text/plain" href="/llms.txt">', f'{tag}\n  <link rel="alternate" type="text/plain" href="/llms.txt">', 1)
            hp.write_text(htxt, encoding="utf-8")


def main() -> None:
    data = load_source()
    write(DIST / "agent-manifest.json", json.dumps(manifest(data), ensure_ascii=False, indent=2) + "\n")
    write(DIST / "llms.txt", concise_llms(data))
    write(DIST / "llms-full.txt", full_llms(data))
    write_product_derivatives(data)
    build_top_page_markdowns(data)
    write_sitemap(data)
    update_homepage_jsonld(data)
    for html_path in sorted(DIST.rglob("*.html")):
        html_path.write_text(
            inject_ga_snippet(html_path.read_text(encoding="utf-8")),
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
