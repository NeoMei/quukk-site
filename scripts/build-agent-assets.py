#!/usr/bin/env python3
"""Generate deterministic product catalog and agent discovery assets from data/agent-products.json."""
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


def load_source() -> dict[str, Any]:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    if data.get("schema_version") != "1":
        raise ValueError("unsupported schema_version")
    if not isinstance(data.get("products"), list) or not data["products"]:
        raise ValueError("products must be a non-empty list")
    ids: set[str] = set()
    required = {
        "id", "category", "name_zh", "name_en", "url", "display_domain",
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


def app_category_schema(category: str) -> str:
    if category == "application":
        return "AI application"
    if category == "industry":
        return "Business intelligence application"
    return "AI infrastructure"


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
                "display_domain": product["display_domain"],
                "partner_supported": bool(product["partner_supported"]),
                "role": {"zh-CN": product["role_zh"], "en": product["role_en"]},
                "tagline": {"zh-CN": product["tagline_zh"], "en": product["tagline_en"]},
                "audience": {"zh-CN": product["audience_zh"], "en": product["audience_en"]},
                "highlights": {"zh-CN": product["highlights_zh"], "en": product["highlights_en"]},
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
        "site": {
            "name": site["name"],
            "url": site["url"],
            "languages": site["languages"],
            "description": {"zh-CN": site["description_zh"], "en": site["description_en"]},
            "contact": site["contact"],
        },
        "catalog": site["catalog"],
        "partner_portal": site["partner_portal"],
        "glossary": site["glossary"],
        "brand": site["brand"],
        "discovery": {
            "llms": "https://www.quukk.com/llms.txt",
            "llms_full": "https://www.quukk.com/llms-full.txt",
            "manifest": "https://www.quukk.com/agent-manifest.json",
            "sitemap": "https://www.quukk.com/sitemap.xml",
            "products_zh": site["catalog"]["zh"],
            "products_en": site["catalog"]["en"],
            "note": "llms-full.txt is a convenience export, not a standardized protocol. No public business actions are exposed by this manifest.",
        },
        "products": products,
    }


def concise_llms(data: dict[str, Any]) -> str:
    site = data["site"]
    lines = [
        "# quukk",
        "",
        f"> {site['description_zh']}",
        "",
        "## 产品总览与机器可读入口",
        "",
        f"- [全系产品目录（中文）]({site['catalog']['zh']}): 全部产品的定位、适用客群、核心卖点、官网跳转与合伙人推广指引。",
        f"- [All Products Catalog (English)]({site['catalog']['en']}): Full product lineup, target audiences, key capabilities and direct links.",
        "- [agent-manifest.json](https://www.quukk.com/agent-manifest.json): 产品、能力、限制、状态、来源和最后核验日期。",
        "- [完整文本导出 llms-full.txt](https://www.quukk.com/llms-full.txt): 方便模型读取的完整文本；它不是正式标准。",
        "- [术语表](https://www.quukk.com/glossary.html): Agentor 与 AgentOrg 的定义。",
        "",
    ]
    sections = (
        ("application", "## 重点推广应用（AI 生产力与协作）"),
        ("industry", "## 行业与数据应用"),
        ("support", "## 支撑平台"),
    )
    for category, heading in sections:
        lines.extend([heading, ""])
        for product in data["products"]:
            if product["category"] == category:
                partner_tag = "（支持合伙人推广）" if product["partner_supported"] else ""
                lines.append(
                    f"- [{product['name_zh']}]({product['url']}){partner_tag}: {product['description_zh']} 适用客群：{product['audience_zh']}。"
                    f" [产品页](https://www.quukk.com/products/{product['id']}.html) [Markdown](https://www.quukk.com/products/{product['id']}.md)"
                )
        lines.append("")
    lines.extend(
        [
            "## 内容边界",
            "",
            "- 产品条目当前记录的是公开介绍，status 为 public_description。",
            "- 页面中的界面截图可能是演示数据或界面示例，不等同于生产环境能力验收。",
            "- 本站没有在此清单中声明匿名 API、MCP 工具或可直接执行的业务动作。",
            "- 每个产品条目的 evidence 和 last_verified 字段用于追溯来源和核验时间。",
            "",
        ]
    )
    return "\n".join(lines)


def full_llms(data: dict[str, Any]) -> str:
    site = data["site"]
    lines = [
        "# quukk full machine-readable text",
        "",
        "> This is a convenience export for retrieval. It is not a standardized protocol and does not grant access to private data.",
        "",
        "## Site",
        "",
        f"- Name: {site['name']}",
        f"- URL: {site['url']}",
        f"- Product catalog (zh): {site['catalog']['zh']}",
        f"- Product catalog (en): {site['catalog']['en']}",
        f"- Partner portal: {site['partner_portal']['landing']}",
        f"- 中文说明: {site['description_zh']}",
        f"- English description: {site['description_en']}",
        f"- Glossary (zh): {site['glossary']['zh']}",
        f"- Glossary (en): {site['glossary']['en']}",
        "",
    ]
    sections = (
        ("application", "Application products"),
        ("industry", "Industry and data applications"),
        ("support", "Support platforms"),
    )
    for category, heading in sections:
        lines.extend([f"## {heading}", ""])
        for product in data["products"]:
            if product["category"] != category:
                continue
            lines.extend(
                [
                    f"### {product['name_en']} / {product['name_zh']}",
                    "",
                    f"- ID: {product['id']}",
                    f"- Official URL: {product['url']}",
                    f"- Partner promotion supported: {'yes' if product['partner_supported'] else 'no'}",
                    f"- Role: {product['role_zh']} / {product['role_en']}",
                    f"- Detail page (zh): https://www.quukk.com/products/{product['id']}.html",
                    f"- Detail page (en): https://www.quukk.com/en/products/{product['id']}.html",
                    f"- Description (zh): {product['description_zh']}",
                    f"- Description (en): {product['description_en']}",
                    f"- Target audience (zh): {product['audience_zh']}",
                    f"- Target audience (en): {product['audience_en']}",
                    f"- Access: {product.get('access', 'external_site')}",
                    f"- Status: {product['status']}",
                    f"- Last verified: {product['last_verified']}",
                    "- Highlights (zh):",
                    *[f"  - {h}" for h in product["highlights_zh"]],
                    "- Capabilities:",
                ]
            )
            for capability in product["capabilities"]:
                lines.append(
                    f"  - {capability['name_zh']} / {capability['name_en']} ({capability['status']})"
                )
            lines.append("- Limits:")
            lines.extend(f"  - {limit}" for limit in product["limits"])
            lines.append("- Actions: none declared")
            lines.append("- Evidence:")
            for evidence in product["evidence"]:
                note = evidence.get("note_zh", "")
                lines.append(f"  - {evidence['kind']}: {evidence['url']} {note}".rstrip())
            lines.append("")
    lines.extend(
        [
            "## Boundaries",
            "",
            "- A public description is not a production acceptance report.",
            "- Screenshots marked as examples or demo data should be treated as illustrative.",
            "- No public business actions are declared by this export.",
            "",
        ]
    )
    return "\n".join(lines)


def product_json(product: dict[str, Any], language: str) -> dict[str, Any]:
    is_english = language == "en"
    return {
        "schema_version": "1",
        "id": product["id"],
        "category": product["category"],
        "name": product["name_en"] if is_english else product["name_zh"],
        "aliases": product.get("aliases", []),
        "role": product["role_en"] if is_english else product["role_zh"],
        "tagline": product["tagline_en"] if is_english else product["tagline_zh"],
        "description": product["description_en"] if is_english else product["description_zh"],
        "audience": product["audience_en"] if is_english else product["audience_zh"],
        "highlights": product["highlights_en"] if is_english else product["highlights_zh"],
        "partner_supported": bool(product["partner_supported"]),
        "url": product["url"],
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
        "limits": product["limits"],
        "access": product.get("access", "external_site"),
        "actions": product["actions"],
        "status": product["status"],
        "last_verified": product["last_verified"],
        "evidence": product["evidence"],
    }


def product_markdown(product: dict[str, Any], language: str) -> str:
    is_english = language == "en"
    name = product["name_en"] if is_english else product["name_zh"]
    description = product["description_en"] if is_english else product["description_zh"]
    audience = product["audience_en"] if is_english else product["audience_zh"]
    highlights = "\n".join(
        f"- {item}" for item in (product["highlights_en"] if is_english else product["highlights_zh"])
    )
    capability_lines = [
        f"- {item['name_en'] if is_english else item['name_zh']} (`{item['status']}`)"
        for item in product["capabilities"]
    ]
    limits = "\n".join(f"- {item}" for item in product["limits"])
    evidence = "\n".join(
        f"- `{item['kind']}`: {item['url']}"
        + (f" — {item['note_en']}" if is_english and item.get("note_en") else f" — {item['note_zh']}" if item.get("note_zh") else "")
        for item in product["evidence"]
    )
    if is_english:
        labels = {
            "audience": "Target audience",
            "highlights": "Key selling points",
            "capabilities": "Capabilities",
            "limits": "Limits",
            "access": "Access",
            "partner": "Partner promotion",
            "partner_val": "Supported via UniHub Partner Center (https://unihub.quukk.com/partner)" if product["partner_supported"] else "Direct product access",
            "status": "Evidence status",
            "verified": "Last verified",
            "official": "Official product URL",
            "catalog": "Full product catalog",
            "actions": "Public actions",
        }
        actions = "None declared."
    else:
        labels = {
            "audience": "适用客群",
            "highlights": "核心卖点",
            "capabilities": "能力",
            "limits": "边界",
            "access": "访问方式",
            "partner": "合伙人推广支持",
            "partner_val": "已接入归一 UniHub 合伙人推广（https://unihub.quukk.com/partner）" if product["partner_supported"] else "产品官网直达",
            "status": "证据状态",
            "verified": "最后核验",
            "official": "官方产品入口",
            "catalog": "返回全系产品列表",
            "actions": "公开动作",
        }
        actions = "当前未声明公开动作。"
    return "\n".join(
        [
            f"# {name}",
            "",
            f"{description}",
            "",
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
            f"## {labels['limits']}",
            "",
            limits,
            "",
            f"- **{labels['official']}**: {product['url']}",
            f"- **{labels['partner']}**: {labels['partner_val']}",
            f"- **{labels['catalog']}**: {catalog_url(language)}",
            f"- **{labels['access']}**: {product.get('access', 'external_site')}",
            f"- **{labels['status']}**: {product['status']}",
            f"- **{labels['verified']}**: {product['last_verified']}",
            f"- **{labels['actions']}**: {actions}",
            "",
            "## Evidence / 证据",
            "",
            evidence,
            "",
            ("This page records public descriptions and evidence boundaries; it is not a production acceptance report." if is_english else "本页记录公开介绍及证据边界，不是生产环境验收报告。"),
            "",
        ]
    )


def product_jsonld(product: dict[str, Any], language: str) -> dict[str, Any]:
    is_english = language == "en"
    page = detail_url(product, language)
    name = product["name_en"] if is_english else product["name_zh"]
    description = product["description_en"] if is_english else product["description_zh"]
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "SoftwareApplication",
                "@id": f"{page}#software",
                "name": name,
                "alternateName": product.get("aliases", []),
                "description": description,
                "url": page,
                "sameAs": product["url"],
                "applicationCategory": app_category_schema(product["category"]),
                "featureList": [item["name_en"] if is_english else item["name_zh"] for item in product["capabilities"]],
                "dateModified": product["last_verified"],
                "isPartOf": {"@id": "https://www.quukk.com/#website"},
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{page}#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "quukk", "item": "https://www.quukk.com/en/" if is_english else "https://www.quukk.com/"},
                    {"@type": "ListItem", "position": 2, "name": "All products" if is_english else "产品列表", "item": catalog_url(language)},
                    {"@type": "ListItem", "position": 3, "name": name, "item": page},
                ],
            },
        ],
    }


def product_html(product: dict[str, Any], language: str) -> str:
    is_english = language == "en"
    page = detail_url(product, language)
    name = product["name_en"] if is_english else product["name_zh"]
    description = product["description_en"] if is_english else product["description_zh"]
    audience = product["audience_en"] if is_english else product["audience_zh"]
    highlights = "".join(
        f"<li>{escape(item)}</li>"
        for item in (product["highlights_en"] if is_english else product["highlights_zh"])
    )
    capabilities = "".join(
        f'<li><strong>{escape(item["name_en"] if is_english else item["name_zh"])}</strong> <span class="status">({escape(item["status"])})</span></li>'
        for item in product["capabilities"]
    )
    limits = "".join(f"<li>{escape(item)}</li>" for item in product["limits"])
    evidence = "".join(
        f'<li><code>{escape(item["kind"])}</code> · <a href="{escape(item["url"])}">{escape(item["url"])}</a>'
        + (f' · {escape(item["note_en"])}' if is_english and item.get("note_en") else f' · {escape(item["note_zh"])}' if item.get("note_zh") else "")
        + "</li>"
        for item in product["evidence"]
    )
    if is_english:
        title = f"{name} | quukk product details"
        labels = {
            "home": "quukk home",
            "catalog": "All products",
            "other": "中文",
            "audience": "Target audience",
            "highlights": "Key selling points",
            "capabilities": "Capabilities",
            "limits": "Limits",
            "access": "Access",
            "partner": "Partner promotion",
            "partner_yes": "Supported — generate referral links in UniHub Partner Center",
            "partner_no": "Direct product access",
            "status": "Evidence status",
            "verified": "Last verified",
            "evidence": "Evidence",
            "official": "Open official product",
            "actions": "Public actions",
            "none": "None declared",
            "note": "This page records public descriptions and evidence boundaries; it is not a production acceptance report.",
        }
        other_page = detail_url(product, "zh")
        catalog_href = "/en/products/"
    else:
        title = f"{name}｜quukk 产品说明"
        labels = {
            "home": "quukk 首页",
            "catalog": "产品列表",
            "other": "EN",
            "audience": "适用客群",
            "highlights": "核心卖点",
            "capabilities": "能力",
            "limits": "边界",
            "access": "访问方式",
            "partner": "合伙人推广支持",
            "partner_yes": "支持合伙人推广（可前往归一 UniHub 获取专属推广链接）",
            "partner_no": "产品官网直达",
            "status": "证据状态",
            "verified": "最后核验",
            "evidence": "证据",
            "official": "打开官方产品入口",
            "actions": "公开动作",
            "none": "当前未声明公开动作",
            "note": "本页记录公开介绍及证据边界，不是生产环境验收报告。",
        }
        other_page = detail_url(product, "en")
        catalog_href = "/products/"
    jsonld = json.dumps(product_jsonld(product, language), ensure_ascii=False, indent=2)
    partner_dd = (
        f'<a href="https://unihub.quukk.com/partner" target="_blank" rel="noopener noreferrer">{escape(labels["partner_yes"])} ↗</a>'
        if product["partner_supported"]
        else escape(labels["partner_no"])
    )
    return f'''<!doctype html>
<html lang="{'en' if is_english else 'zh-CN'}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{page}">
  <link rel="alternate" hreflang="zh-CN" href="{detail_url(product, 'zh')}">
  <link rel="alternate" hreflang="en" href="{detail_url(product, 'en')}">
  <link rel="alternate" hreflang="x-default" href="{detail_url(product, 'zh')}">
  <link rel="alternate" type="text/markdown" href="{page[:-5]}.md">
  <link rel="alternate" type="application/json" href="{page[:-5]}.json">
  <script src="/language.js"></script>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <script type="application/ld+json">{jsonld}</script>
  <style>
    :root {{ color-scheme: light; font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", sans-serif; color: #382c24; background: #faf7f2; }}
    body {{ max-width: 880px; margin: 0 auto; padding: 32px 22px 64px; line-height: 1.7; }}
    a {{ color: #8b482e; }}
    header {{ border-bottom: 1px solid #ddcdbd; margin-bottom: 36px; padding-bottom: 18px; }}
    nav {{ display: flex; flex-wrap: wrap; gap: 16px; font-size: .95rem; }}
    h1 {{ font-size: clamp(2rem, 5vw, 3.3rem); line-height: 1.15; margin: 20px 0 12px; }}
    h2 {{ margin-top: 34px; font-size: 1.35rem; }}
    .lede {{ font-size: 1.15rem; max-width: 68ch; }}
    .meta {{ background: #f1e7dc; border-radius: 8px; padding: 18px 20px; }}
    .meta dt {{ font-weight: 700; }}
    .meta dd {{ margin: 0 0 10px; }}
    .status {{ color: #756454; font-size: .9em; }}
    code {{ font-size: .9em; }}
    footer {{ border-top: 1px solid #ddcdbd; margin-top: 48px; padding-top: 18px; font-size: .92rem; color: #756454; }}
  </style>
</head>
<body>
  <header>
    <nav aria-label="{escape(labels['home'])}"><a href="{'/en/' if is_english else '/'}">{escape(labels['home'])}</a><a href="{catalog_href}">{escape(labels['catalog'])}</a><a href="{escape(other_page)}" data-language="{'zh' if is_english else 'en'}" lang="{'zh-CN' if is_english else 'en'}">{escape(labels['other'])}</a><a href="/agent-manifest.json">agent-manifest.json</a><a href="/llms.txt">llms.txt</a></nav>
    <h1>{escape(name)}</h1>
    <p class="lede">{escape(description)}</p>
  </header>
  <main>
    <section aria-labelledby="audience-title"><h2 id="audience-title">{escape(labels['audience'])}</h2><p>{escape(audience)}</p></section>
    <section aria-labelledby="highlights-title"><h2 id="highlights-title">{escape(labels['highlights'])}</h2><ul>{highlights}</ul></section>
    <section aria-labelledby="capabilities-title"><h2 id="capabilities-title">{escape(labels['capabilities'])}</h2><ul>{capabilities}</ul></section>
    <section aria-labelledby="limits-title"><h2 id="limits-title">{escape(labels['limits'])}</h2><ul>{limits}</ul></section>
    <section aria-labelledby="metadata-title"><h2 id="metadata-title">{escape(labels['status'])}</h2><dl class="meta"><dt>{escape(labels['official'])}</dt><dd><a href="{escape(product['url'])}" target="_blank" rel="noopener noreferrer">{escape(product['url'])}</a></dd><dt>{escape(labels['partner'])}</dt><dd>{partner_dd}</dd><dt>{escape(labels['access'])}</dt><dd>{escape(product.get('access', 'external_site'))}</dd><dt>{escape(labels['status'])}</dt><dd>{escape(product['status'])}</dd><dt>{escape(labels['verified'])}</dt><dd>{escape(product['last_verified'])}</dd><dt>{escape(labels['actions'])}</dt><dd>{escape(labels['none'])}</dd></dl></section>
    <section aria-labelledby="evidence-title"><h2 id="evidence-title">{escape(labels['evidence'])}</h2><ul>{evidence}</ul><p>{escape(labels['note'])}</p></section>
  </main>
  <footer><a href="{catalog_href}">{escape(labels['catalog'])}</a> · <a href="{page[:-5]}.md">Markdown</a> · <a href="{page[:-5]}.json">JSON</a> · <a href="/sitemap.xml">sitemap.xml</a></footer>
</body>
</html>
'''


def render_product_logo(product: dict[str, Any], is_english: bool) -> str:
    alt = ""
    if product["logo_kind"] == "mask":
        return '<span class="catalog-logo catalog-logo-wiki" aria-hidden="true"></span>'
    return (
        f'<img class="catalog-logo" src="{escape(product["logo_src"])}" '
        f'alt="{alt}" width="40" height="40" loading="lazy">'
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
    if product.get("preview_image"):
        preview_button = (
            f'<button type="button" class="catalog-link-quiet screenshot-open" '
            f'data-full-image="{escape(product["preview_image"])}" '
            f'data-image-title="{escape(preview_title)}">{escape(preview_label)}</button>'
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
              <a class="catalog-domain-link" href="{escape(product['url'])}" target="_blank" rel="noopener noreferrer">{escape(product['display_domain'])}</a>
              <button type="button" class="catalog-copy-btn" data-copy-url="{escape(product['url'])}" data-label-default="{escape(copy_label)}" data-label-copied="{escape(copied_label)}" hidden>{escape(copy_label)}</button>
            </div>
            <div class="catalog-actions">
              <a class="catalog-btn catalog-btn-primary" href="{escape(product['url'])}" target="_blank" rel="noopener noreferrer">{escape(open_label)}<span class="glyph" aria-hidden="true">↗</span></a>
              {partner_button}
              <div class="catalog-quiet-links">
                {preview_button}
                <a class="catalog-link-quiet" href="{detail_href}">{escape(spec_label)} →</a>
              </div>
            </div>
          </div>
        </article>'''


def catalog_jsonld(data: dict[str, Any], language: str) -> dict[str, Any]:
    is_english = language == "en"
    page_url = catalog_url(language)
    home_url = "https://www.quukk.com/en/" if is_english else "https://www.quukk.com/"
    products = data["products"]
    latest = max(p["last_verified"] for p in products)
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": "All quukk Products & Partner Promotion Directory" if is_english else "quukk 全系产品目录与推广导航",
                "description": (
                    "Complete directory of quukk AI applications, vertical tender intelligence products, and core account & API infrastructure with direct links and partner promotion guidance."
                    if is_english
                    else "汇总 quukk 旗下全部 AI 生产力应用、招投标行业应用与统一账户网关底座，清晰呈现产品定位、适用客群、核心卖点、直达入口与合伙人推广指南。"
                ),
                "inLanguage": "en" if is_english else "zh-CN",
                "dateModified": latest,
                "isPartOf": {"@id": "https://www.quukk.com/#website"},
                "mainEntity": {"@id": f"{page_url}#catalog-list"},
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"},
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
            *[
                {
                    "@type": "SoftwareApplication",
                    "@id": f"{detail_url(p, language)}#software",
                    "name": p["name_en"] if is_english else p["name_zh"],
                    "alternateName": p.get("aliases", []),
                    "description": p["description_en"] if is_english else p["description_zh"],
                    "url": detail_url(p, language),
                    "sameAs": p["url"],
                    "applicationCategory": app_category_schema(p["category"]),
                    "featureList": [c["name_en"] if is_english else c["name_zh"] for c in p["capabilities"]],
                    "dateModified": p["last_verified"],
                    "isPartOf": {"@id": "https://www.quukk.com/#website"},
                }
                for p in products
            ],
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
    jsonld = json.dumps(catalog_jsonld(data, language), ensure_ascii=False, indent=2)

    if is_english:
        return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#FAF7F2">
  <title>All Products &amp; Partner Catalog | quukk AI Applications, Tender Radar &amp; Core Platforms</title>
  <link rel="canonical" href="https://www.quukk.com/en/products/">
  <link rel="alternate" hreflang="zh-CN" href="https://www.quukk.com/products/">
  <link rel="alternate" hreflang="en" href="https://www.quukk.com/en/products/">
  <link rel="alternate" hreflang="x-default" href="https://www.quukk.com/products/">
  <script src="/language.js?v=20261212-catalog"></script>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="alternate" type="text/plain" href="/llms.txt">
  <link rel="describedby" type="application/json" href="/agent-manifest.json">
  <link rel="stylesheet" href="/styles.css?v=20261103-footer">
  <link rel="stylesheet" href="/hero-refresh.css">
  <link rel="stylesheet" href="/language.css">
  <link rel="stylesheet" href="/products-catalog.css?v=20261212-catalog">
  <script src="/products-catalog.js?v=20261212-catalog" defer></script>
  <meta name="description" content="Explore all {len(products)} quukk products in one directory: SuperWagie, AgentWiki, XuanGene, Knowisp, AgentBB, Tender Radar, BiddingInfo, UniHub, LLMRouter and APIRouter — with target customers, selling points, direct links and partner promotion entry.">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta property="og:site_name" content="quukk">
  <meta property="og:title" content="All Products &amp; Partner Catalog | quukk">
  <meta property="og:description" content="Complete lineup of quukk AI productivity apps, tender intelligence platforms and unified account/gateway infrastructure with direct access and partner promotion entry.">
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://www.quukk.com/en/products/">
  <meta property="og:locale" content="en_US">
  <meta property="og:locale:alternate" content="zh_CN">
  <meta property="og:image" content="https://www.quukk.com/assets/quukk-warm-sculpture.jpg">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="All Products &amp; Partner Catalog | quukk">
  <meta name="twitter:description" content="Explore all {len(products)} quukk products, target customers, core capabilities, direct links and partner referral portal.">
  <meta name="twitter:image" content="https://www.quukk.com/assets/quukk-warm-sculpture.jpg">
  <script type="application/ld+json">
{jsonld}
  </script>
</head>
<body class="catalog-page">
  <a class="skip-link" href="#main">Skip to main content</a>

  <header class="site-header frame">
    <a href="/en/" class="wordmark" aria-label="quukk home"><img src="/assets/brand/quukk-logo-warm.svg" alt="quukk" width="164" height="42"></a>
    <nav id="main-nav" aria-label="Catalog navigation">
      <a href="#section-application">AI apps</a>
      <a href="#section-industry">Industry apps</a>
      <a href="#section-support">Infrastructure</a>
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
        <p class="catalog-lede">A single directory of quukk&rsquo;s AI work applications, vertical tender intelligence platforms, and unified account and API gateways. Review what each product solves, who it is built for, jump straight to its live site, or generate dedicated partner referral links.</p>
        <div class="catalog-hero-actions">
          <a class="button" href="https://unihub.quukk.com/partner" target="_blank" rel="noopener noreferrer">UniHub Partner Center<span class="glyph" aria-hidden="true">↗</span></a>
          <a class="catalog-secondary-btn" href="#catalog-controls">Browse all {len(products)} products ↓</a>
        </div>
      </div>

      <aside class="catalog-board" aria-label="Product portfolio summary">
        <img class="catalog-board-mark" src="/assets/brand/quukk-symbol-warm.svg" alt="" width="224" height="224" aria-hidden="true">
        <p class="catalog-board-kicker">Portfolio overview · {len(products)} live entries</p>
        <dl class="catalog-board-groups">
          <div>
            <dt><a href="#section-application">01 · Core AI applications ({len(apps)})</a></dt>
            <dd>SuperWagie · AgentWiki · XuanGene · Knowisp · AgentBB</dd>
          </div>
          <div>
            <dt><a href="#section-industry">02 · Industry &amp; data apps ({len(industry)})</a></dt>
            <dd>Tender Radar (Appraisal) · BiddingInfo (All-industry)</dd>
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
        <button type="button" class="filter-pill" aria-pressed="false" data-filter="industry">Industry &amp; data ({len(industry)})</button>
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
          <span class="catalog-section-index">02 · Vertical SaaS &amp; Market Intelligence</span>
          <h2 id="heading-industry">Industry &amp; Data Applications</h2>
        </div>
        <p>High-frequency national bidding radar, award tracking, and buyer/competitor profiling products built for clear B2B commercial scenarios and direct subscription conversion.</p>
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
            <p>Select any connected app (SuperWagie, AgentWiki, Knowisp, AgentBB, Tender Radar or BiddingInfo) to generate a product-specific referral link &amp; QR code, or share one universal ecosystem link.</p>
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
  </main>

  <dialog class="image-viewer" aria-labelledby="image-viewer-title"><div class="viewer-toolbar"><p id="image-viewer-title"></p><button class="viewer-close" type="button" aria-label="Close full-size image">Close <span aria-hidden="true">×</span></button></div><div class="viewer-scroll"><img id="viewer-image" alt=""></div><p class="viewer-hint">Scroll to explore the full interface</p></dialog>

  <footer class="site-footer"><div class="frame">
    <div class="footer-bottom"><span>© <span id="year">2026</span> quukk</span><span>Put AI to work.</span><a href="/en/">Home</a><a href="mailto:quukk2026@agent.qq.com">quukk2026@agent.qq.com<span class="glyph" aria-hidden="true">↗</span></a><a href="/en/brand.html">Brand &amp; logo</a><a href="/llms.txt">Agent index</a><a href="/agent-manifest.json">agent-manifest.json</a><a href="#" class="back-top">Back to top ↑</a></div>
  </div></footer>
</body>
</html>'''

    return f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#FAF7F2">
  <title>全系产品列表与推广目录｜quukk AI 应用、招投标雷达与支撑平台一览</title>
  <link rel="canonical" href="https://www.quukk.com/products/">
  <link rel="alternate" hreflang="zh-CN" href="https://www.quukk.com/products/">
  <link rel="alternate" hreflang="en" href="https://www.quukk.com/en/products/">
  <link rel="alternate" hreflang="x-default" href="https://www.quukk.com/products/">
  <script src="/language.js?v=20261212-catalog"></script>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="alternate" type="text/plain" href="/llms.txt">
  <link rel="describedby" type="application/json" href="/agent-manifest.json">
  <link rel="stylesheet" href="/styles.css?v=20261103-footer">
  <link rel="stylesheet" href="/hero-refresh.css">
  <link rel="stylesheet" href="/language.css">
  <link rel="stylesheet" href="/products-catalog.css?v=20261212-catalog">
  <script src="/products-catalog.js?v=20261212-catalog" defer></script>
  <meta name="description" content="一页看清 quukk 全系 {len(products)} 款产品与平台：犇马 SuperWagie、天枢 AgentWiki、璇玑 XuanGene、灵犀 Knowisp、虾说 AgentBB、估界 Tender Radar、标讯雷达 BiddingInfo、归一 UniHub、万流 LLMRouter 与 APIRouter，包含产品定位、适用客群、核心卖点、官网跳转与经销商合伙人推广入口。">
  <meta name="keywords" content="quukk产品列表,quukk推广目录,分销合伙人,犇马 SuperWagie,天枢 AgentWiki,璇玑 XuanGene,灵犀 Knowisp,虾说 AgentBB,估界 Tender Radar,标讯雷达 BiddingInfo,归一 UniHub,万流 LLMRouter,APIRouter">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta property="og:site_name" content="quukk">
  <meta property="og:title" content="全系产品列表与推广目录｜quukk">
  <meta property="og:description" content="集中展示 quukk 旗下 AI 生产力应用、招投标行业情报产品与统一账户网关底座，方便经销商与企业客户快速了解定位、客群并一键直达。">
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://www.quukk.com/products/">
  <meta property="og:locale" content="zh_CN">
  <meta property="og:locale:alternate" content="en_US">
  <meta property="og:image" content="https://www.quukk.com/assets/quukk-warm-sculpture.jpg">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="全系产品列表与推广目录｜quukk">
  <meta name="twitter:description" content="集中展示 quukk 全系 {len(products)} 款产品定位、适用客群、核心卖点、官网直达入口与合伙人推广指引。">
  <meta name="twitter:image" content="https://www.quukk.com/assets/quukk-warm-sculpture.jpg">
  <script type="application/ld+json">
{jsonld}
  </script>
</head>
<body class="catalog-page">
  <a class="skip-link" href="#main">跳到主要内容</a>

  <header class="site-header frame">
    <a href="/" class="wordmark" aria-label="quukk 首页"><img src="/assets/brand/quukk-logo-warm.svg" alt="quukk" width="164" height="42"></a>
    <nav id="main-nav" aria-label="产品目录导航">
      <a href="#section-application">重点应用</a>
      <a href="#section-industry">行业应用</a>
      <a href="#section-support">支撑底座</a>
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
        <p class="catalog-lede">这里汇总了 quukk 旗下的 AI 生产力与协作应用、垂直行业商机数据产品，以及统一身份与网关支撑底座。无论你是为企业选型，还是作为经销商与分销合伙人向客户推介产品，都能在此快速了解每款产品解决什么问题、适合推给哪些客群，并直接跳转体验或获取推广链接。</p>
        <div class="catalog-hero-actions">
          <a class="button" href="https://unihub.quukk.com/partner" target="_blank" rel="noopener noreferrer">前往归一获取推广链接<span class="glyph" aria-hidden="true">↗</span></a>
          <a class="catalog-secondary-btn" href="#catalog-controls">浏览全部 {len(products)} 款产品 ↓</a>
        </div>
      </div>

      <aside class="catalog-board" aria-label="产品版图概览">
        <img class="catalog-board-mark" src="/assets/brand/quukk-symbol-warm.svg" alt="" width="224" height="224" aria-hidden="true">
        <p class="catalog-board-kicker">产品版图速览 · 共 {len(products)} 款在线产品与平台</p>
        <dl class="catalog-board-groups">
          <div>
            <dt><a href="#section-application">01 · 重点推广应用（{len(apps)} 款）</a></dt>
            <dd>犇马 SuperWagie · 天枢 AgentWiki · 璇玑 XuanGene · 灵犀 Knowisp · 虾说 AgentBB</dd>
          </div>
          <div>
            <dt><a href="#section-industry">02 · 行业与数据应用（{len(industry)} 款）</a></dt>
            <dd>估界 Tender Radar（评估行业） · 标讯雷达 BiddingInfo（全行业招投标）</dd>
          </div>
          <div>
            <dt><a href="#section-support">03 · 支撑底座（{len(support)} 款）</a></dt>
            <dd>归一 UniHub · 万流 LLMRouter · APIRouter</dd>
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
        <button type="button" class="filter-pill" aria-pressed="false" data-filter="industry">行业与数据应用（{len(industry)}）</button>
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
          <span class="catalog-section-index">02 · 垂直商机与招投标大数据情报</span>
          <h2 id="heading-industry">行业与数据应用</h2>
        </div>
        <p>紧贴企业获客与投标刚需的标讯情报产品，业务价值直观、客群边界清晰，适合面向评估咨询机构及各类 ToB 销售团队重点推广。</p>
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
  </main>

  <dialog class="image-viewer" aria-labelledby="image-viewer-title"><div class="viewer-toolbar"><p id="image-viewer-title"></p><button class="viewer-close" type="button" aria-label="关闭大图">关闭 <span aria-hidden="true">×</span></button></div><div class="viewer-scroll"><img id="viewer-image" alt=""></div><p class="viewer-hint">可滚动查看完整界面</p></dialog>

  <footer class="site-footer"><div class="frame">
    <div class="footer-bottom"><span>© <span id="year">2026</span> quukk</span><span>让智能，成为生产力。</span><a href="/">官网首页</a><a href="mailto:quukk2026@agent.qq.com">quukk2026@agent.qq.com<span class="glyph" aria-hidden="true">↗</span></a><a href="/brand.html">品牌与标志</a><a href="/llms.txt">Agent 入口</a><a href="/agent-manifest.json">agent-manifest.json</a><a href="#" class="back-top">回到顶部 ↑</a></div>
  </div></footer>
</body>
</html>'''


def write_product_derivatives(data: dict[str, Any]) -> None:
    for language in ("zh", "en"):
        directory = DIST / ("en/products" if language == "en" else "products")
        directory.mkdir(parents=True, exist_ok=True)
        write(directory / "index.html", catalog_html(data, language))
        for product in data["products"]:
            stem = directory / product["id"]
            write(stem.with_suffix(".html"), product_html(product, language))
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
    add_pair("/glossary.html", "/en/glossary.html", "2026-11-14")
    add_pair("/brand.html", "/en/brand.html", "2026-11-08")
    for product in data["products"]:
        add_pair(f"/products/{product['id']}.html", f"/en/products/{product['id']}.html", product["last_verified"])

    if hasattr(ET, "indent"):
        ET.indent(root, space="  ")
    write(DIST / "sitemap.xml", ET.tostring(root, encoding="unicode", xml_declaration=True))


def update_homepage_jsonld(data: dict[str, Any]) -> None:
    """Keep the homepage entity graph aligned with the product source of truth."""
    latest = max(p["last_verified"] for p in data["products"])
    for relative, language in (("index.html", "zh"), ("en/index.html", "en")):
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
        homepage = "https://www.quukk.com/en/" if language == "en" else "https://www.quukk.com/"
        webpage = next((node for node in graph if node.get("@type") == "CollectionPage"), None)
        if webpage is not None:
            webpage["dateModified"] = latest
            webpage["hasPart"] = [
                {"@id": f"https://www.quukk.com/{'en/' if language == 'en' else ''}products/{p['id']}.html#software"}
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
                    "name": p["name_en"] if language == "en" else p["name_zh"],
                    "url": f"https://www.quukk.com/{'en/' if language == 'en' else ''}products/{p['id']}.html",
                }
                for index, p in enumerate(app_products, 1)
            ]
        breadcrumb_id = f"{homepage}#breadcrumb"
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
            ("industry-list", "industry", "行业与数据应用", "Industry and data applications"),
            ("support-list", "support", "支撑平台", "Support platforms"),
        ):
            list_id = f"{homepage}#{list_suffix}"
            cat_products = [p for p in data["products"] if p["category"] == cat]
            node_payload = {
                "@type": "ItemList",
                "@id": list_id,
                "name": en_name if language == "en" else zh_name,
                "numberOfItems": len(cat_products),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": index,
                        "name": p["name_en"] if language == "en" else p["name_zh"],
                        "url": f"https://www.quukk.com/{'en/' if language == 'en' else ''}products/{p['id']}.html",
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
            detail = f"https://www.quukk.com/{'en/' if language == 'en' else ''}products/{product['id']}.html"
            entity_id = detail + "#software"
            graph.append(
                {
                    "@type": "SoftwareApplication",
                    "@id": entity_id,
                    "name": product["name_en"] if language == "en" else product["name_zh"],
                    "alternateName": product.get("aliases", []),
                    "description": product["description_en"] if language == "en" else product["description_zh"],
                    "url": detail,
                    "sameAs": product["url"],
                    "applicationCategory": app_category_schema(product["category"]),
                    "featureList": [item["name_en"] if language == "en" else item["name_zh"] for item in product["capabilities"]],
                    "dateModified": product["last_verified"],
                    "isPartOf": {"@id": "https://www.quukk.com/#website"},
                }
            )
        payload["@graph"] = graph
        replacement = json.dumps(payload, ensure_ascii=False, indent=2)
        path.write_text(text[:match.start(2)] + replacement + text[match.end(2):], encoding="utf-8")


def write(path: Path, content: str) -> None:
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def main() -> None:
    data = load_source()
    write(DIST / "agent-manifest.json", json.dumps(manifest(data), ensure_ascii=False, indent=2) + "\n")
    write(DIST / "llms.txt", concise_llms(data))
    write(DIST / "llms-full.txt", full_llms(data))
    write_product_derivatives(data)
    write_sitemap(data)
    update_homepage_jsonld(data)


if __name__ == "__main__":
    main()
