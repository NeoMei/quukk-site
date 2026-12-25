#!/usr/bin/env python3
"""Comprehensive technical SEO, Open Graph, hreflang, CLS, internal-link, and JSON-LD validator for dist/."""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
ORIGIN = "https://www.quukk.com"
GA_MEASUREMENT_ID = "G-5QZ8FTGRSQ"


class PageInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.html_lang = ""
        self.in_title = False
        self.title_parts: list[str] = []
        self.in_jsonld = False
        self.jsonld_buf: list[str] = []
        self.jsonld_blocks: list[str] = []
        self.metas: list[dict[str, str]] = []
        self.links: list[dict[str, str]] = []
        self.anchors: list[dict[str, str]] = []
        self.images: list[dict[str, str]] = []
        self.h1_count = 0
        self.main_count = 0
        self.gtag_srcs: list[str] = []
        self.gtag_configs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}
        t = tag.lower()
        if t == "html":
            self.html_lang = attr_map.get("lang", "")
        elif t == "title":
            self.in_title = True
        elif t == "meta":
            self.metas.append(attr_map)
        elif t == "link":
            self.links.append(attr_map)
        elif t == "a":
            self.anchors.append(attr_map)
        elif t == "img":
            self.images.append(attr_map)
        elif t == "h1":
            self.h1_count += 1
        elif t == "main":
            self.main_count += 1
        elif t == "script" and attr_map.get("type", "").lower() == "application/ld+json":
            self.in_jsonld = True
            self.jsonld_buf = []
        elif t == "script" and attr_map.get("src", "").startswith("https://www.googletagmanager.com/"):
            self.gtag_srcs.append(attr_map["src"])

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t == "script" and self.in_jsonld:
            self.in_jsonld = False
            self.jsonld_blocks.append("".join(self.jsonld_buf).strip())

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_jsonld:
            self.jsonld_buf.append(data)

    @property
    def title(self) -> str:
        return "".join(self.title_parts).strip()


def canonical_for_file(rel: Path) -> str:
    posix = rel.as_posix()
    if posix == "index.html":
        return f"{ORIGIN}/"
    if posix.endswith("/index.html"):
        return f"{ORIGIN}/{posix[:-10]}"
    return f"{ORIGIN}/{posix}"


def resolve_local_path(url_or_path: str) -> Path | None:
    parsed = urlparse(url_or_path)
    if parsed.scheme in ("mailto", "tel", "javascript") or (not parsed.scheme and not parsed.path):
        return None
    if parsed.scheme in ("http", "https") and parsed.netloc != "www.quukk.com":
        return None
    clean_path = parsed.path
    if not clean_path.startswith("/"):
        return None
    target = DIST / clean_path.lstrip("/")
    if clean_path.endswith("/"):
        target = target / "index.html"
    return target


def collect_jsonld_ids(obj: Any, defined: set[str], referenced: set[str]) -> None:
    if isinstance(obj, dict):
        keys = set(obj.keys())
        if "@id" in obj and isinstance(obj["@id"], str):
            if keys == {"@id"}:
                referenced.add(obj["@id"])
            else:
                defined.add(obj["@id"])
        for k, v in obj.items():
            if k in ("aggregateRating", "offers"):
                defined.add(f"__FORBIDDEN_{k}__")
            collect_jsonld_ids(v, defined, referenced)
    elif isinstance(obj, list):
        for item in obj:
            collect_jsonld_ids(item, defined, referenced)


def main() -> int:
    errors: list[str] = []
    html_files = sorted(DIST.rglob("*.html"))
    if not html_files:
        print("SEO verification failed: no HTML files found in dist/")
        return 1

    titles_seen: dict[str, str] = {}
    descs_seen: dict[str, str] = {}
    hreflang_by_canonical: dict[str, dict[str, str]] = {}
    expected_canonicals: set[str] = set()

    for path in html_files:
        rel = path.relative_to(DIST)
        label = f"dist/{rel.as_posix()}"
        expected_canonical = canonical_for_file(rel)
        expected_canonicals.add(expected_canonical)
        is_en = rel.as_posix().startswith("en/")

        inspector = PageInspector()
        inspector.feed(path.read_text(encoding="utf-8"))

        raw_html = path.read_text(encoding="utf-8")
        expected_ga_src = f"https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"
        if inspector.gtag_srcs != [expected_ga_src]:
            errors.append(f"{label}: expected single GA4 gtag.js script {expected_ga_src!r}, got {inspector.gtag_srcs}")
        if raw_html.count(f"gtag('config', '{GA_MEASUREMENT_ID}');") != 1:
            errors.append(f"{label}: expected exactly one gtag('config', '{GA_MEASUREMENT_ID}') call")

        expected_lang = "en" if is_en else "zh-CN"
        if inspector.html_lang != expected_lang:
            errors.append(f"{label}: expected <html lang='{expected_lang}'>, got {inspector.html_lang!r}")

        if inspector.h1_count != 1:
            errors.append(f"{label}: expected exactly 1 <h1>, found {inspector.h1_count}")
        if inspector.main_count < 1:
            errors.append(f"{label}: missing <main> landmark")

        # Title check
        title = inspector.title
        if not title or len(title) < 12:
            errors.append(f"{label}: title missing or too short ({title!r})")
        elif title in titles_seen:
            errors.append(f"{label}: duplicate <title> with {titles_seen[title]} ({title!r})")
        else:
            titles_seen[title] = label

        # Meta tags map
        meta_by_name = {m["name"].lower(): m.get("content", "").strip() for m in inspector.metas if m.get("name")}
        meta_by_prop = {m["property"].lower(): m.get("content", "").strip() for m in inspector.metas if m.get("property")}

        desc = meta_by_name.get("description", "")
        if len(desc) < 40:
            errors.append(f"{label}: meta description missing or too short ({len(desc)} chars)")
        elif desc in descs_seen:
            errors.append(f"{label}: duplicate meta description with {descs_seen[desc]}")
        else:
            descs_seen[desc] = label

        if not meta_by_name.get("keywords"):
            errors.append(f"{label}: missing meta keywords")
        robots = meta_by_name.get("robots", "")
        if "index" not in robots or "follow" not in robots or "max-image-preview:large" not in robots or "max-snippet:-1" not in robots:
            errors.append(f"{label}: meta robots should include 'index, follow, max-image-preview:large, max-snippet:-1' (got {robots!r})")

        # Canonical & hreflang
        canonicals = [l.get("href", "") for l in inspector.links if l.get("rel") == "canonical"]
        if canonicals != [expected_canonical]:
            errors.append(f"{label}: canonical mismatch, expected {[expected_canonical]}, got {canonicals}")

        alternates = {
            l["hreflang"]: l.get("href", "")
            for l in inspector.links
            if l.get("rel") == "alternate" and l.get("hreflang")
        }
        for req_hl in ("zh-CN", "en", "x-default"):
            if req_hl not in alternates:
                errors.append(f"{label}: missing hreflang='{req_hl}'")
        hreflang_by_canonical[expected_canonical] = alternates

        # Open Graph & Twitter Card
        required_og = (
            "og:site_name", "og:type", "og:title", "og:description", "og:url",
            "og:locale", "og:locale:alternate", "og:image", "og:image:type",
            "og:image:width", "og:image:height", "og:image:alt",
        )
        for og_key in required_og:
            if not meta_by_prop.get(og_key):
                errors.append(f"{label}: missing Open Graph tag {og_key}")
        if meta_by_prop.get("og:url") != expected_canonical:
            errors.append(f"{label}: og:url ({meta_by_prop.get('og:url')!r}) != canonical ({expected_canonical!r})")

        required_tw = ("twitter:card", "twitter:title", "twitter:description", "twitter:image", "twitter:image:alt")
        for tw_key in required_tw:
            if not meta_by_name.get(tw_key):
                errors.append(f"{label}: missing Twitter Card tag {tw_key}")

        for img_url_val in (meta_by_prop.get("og:image", ""), meta_by_name.get("twitter:image", "")):
            local_og = resolve_local_path(img_url_val)
            if not local_og or not local_og.is_file():
                errors.append(f"{label}: social image does not exist locally: {img_url_val!r}")

        # Images CLS & alt check
        for idx, img in enumerate(inspector.images, 1):
            src = img.get("src", "")
            if not src:
                errors.append(f"{label}: <img> #{idx} has empty src")
            else:
                local_img = resolve_local_path(src)
                if local_img is not None and not local_img.is_file():
                    errors.append(f"{label}: <img> #{idx} points to missing local asset {src!r}")
            if "alt" not in img:
                errors.append(f"{label}: <img> #{idx} ({src}) missing alt attribute")
            if not img.get("width") or not img.get("height"):
                errors.append(f"{label}: <img> #{idx} ({src}) missing explicit width/height (CLS risk)")

        # Links integrity & security check
        for a in inspector.anchors:
            href = a.get("href", "")
            if not href or href.startswith("#"):
                continue
            if a.get("target") == "_blank":
                rel_tokens = set(a.get("rel", "").lower().split())
                if not {"noopener", "noreferrer"}.issubset(rel_tokens):
                    errors.append(f"{label}: target='_blank' link {href!r} missing rel='noopener noreferrer'")
            local_target = resolve_local_path(href)
            if local_target is not None and not local_target.is_file():
                errors.append(f"{label}: broken internal link {href!r} -> {local_target.relative_to(ROOT)}")

        # JSON-LD check
        if len(inspector.jsonld_blocks) != 1:
            errors.append(f"{label}: expected 1 JSON-LD block, found {len(inspector.jsonld_blocks)}")
        else:
            try:
                payload = json.loads(inspector.jsonld_blocks[0])
                graph = payload.get("@graph")
                if not isinstance(graph, list) or not graph:
                    errors.append(f"{label}: JSON-LD must use a non-empty @graph array")
                else:
                    defined_ids: set[str] = set()
                    ref_ids: set[str] = set()
                    collect_jsonld_ids(graph, defined_ids, ref_ids)
                    for forbidden in ("__FORBIDDEN_aggregateRating__", "__FORBIDDEN_offers__"):
                        if forbidden in defined_ids:
                            errors.append(f"{label}: JSON-LD contains unverified commercial rating/price claim ({forbidden})")
                    dangling = sorted(i for i in ref_ids if i not in defined_ids)
                    if dangling:
                        errors.append(f"{label}: JSON-LD has dangling @id references: {dangling}")
                    types = {n.get("@type") for n in graph if isinstance(n, dict)}
                    if "BreadcrumbList" not in types:
                        errors.append(f"{label}: JSON-LD missing BreadcrumbList")
                    if not any(isinstance(n, dict) and isinstance(n.get("speakable"), dict) for n in graph):
                        errors.append(f"{label}: JSON-LD missing SpeakableSpecification on page entity")
                    if rel.as_posix() not in ("brand.html", "en/brand.html"):
                        if "FAQPage" not in types:
                            errors.append(f"{label}: JSON-LD missing FAQPage")
            except json.JSONDecodeError as exc:
                errors.append(f"{label}: invalid JSON-LD ({exc})")

    # Reciprocal hreflang check
    for canonical, alts in hreflang_by_canonical.items():
        for lang_code, target_url in alts.items():
            if target_url not in hreflang_by_canonical:
                errors.append(f"{canonical}: hreflang {lang_code} targets unknown canonical {target_url}")
                continue
            if hreflang_by_canonical[target_url] != alts:
                errors.append(f"{canonical}: non-reciprocal hreflang cluster with {target_url}")

    # Sitemap 1-to-1 canonical coverage check
    sitemap_path = DIST / "sitemap.xml"
    root = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    sitemap_locs = {n.text for n in root.findall("sm:url/sm:loc", ns) if n.text}
    if sitemap_locs != expected_canonicals:
        missing_in_sm = sorted(expected_canonicals - sitemap_locs)
        extra_in_sm = sorted(sitemap_locs - expected_canonicals)
        if missing_in_sm:
            errors.append(f"sitemap.xml missing canonical pages: {missing_in_sm}")
        if extra_in_sm:
            errors.append(f"sitemap.xml contains unexpected URLs: {extra_in_sm}")

    if errors:
        print(f"SEO verification FAILED ({len(errors)} issues):")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(
        f"SEO verification PASSED: {len(html_files)} HTML pages checked "
        f"(unique titles/descriptions, canonicals, reciprocal hreflang, OG/Twitter cards, CLS image dims, internal links, and self-contained JSON-LD graphs)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
