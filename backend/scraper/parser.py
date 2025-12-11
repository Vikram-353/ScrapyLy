from selectolax.parser import HTMLParser
from urllib.parse import urljoin
from typing import Dict, List, Any

from .should_use_JS import JSRenderingDetector

class PageParser:
    def __init__(self, base_url: str):
        self.base_url = base_url

        # Unified noise removal improving readability drastically
        self.noise_selectors = [
            '[id*="cookie"]', '[class*="cookie"]',
            '[id*="gdpr"]', '[class*="gdpr"]',
            '[class*="modal"]', '[class*="popup"]',
            '[class*="newsletter"]', '[role="dialog"]',
            "script", "style", "noscript", "iframe"
        ]


    def parse(self, html: str) -> Dict[str, Any]:
        tree = HTMLParser(html)

        self._remove_noise(tree)

        meta = self._extract_meta(tree)
        sections = self._extract_sections(tree)

        return {
            "url": self.base_url,
            "meta": meta,
            "sections": sections,
            "interactions": {
                "clicks": [],
                "scrolls": 0,
                "pages": [],
            },
            "errors": []
        }

    def should_use_js_rendering(self, result: Dict[str, Any]) -> bool:
        """Detect if the website needs JavaScript (better accuracy)."""

        if not result.get("sections"):
            return True

        total_text = sum(
            len(sec["content"]["text"])
            for sec in result["sections"]
        )

        # pages that look "empty"
        if total_text < 3000:
            return True

        return False
        # detector = JSRenderingDetector()
        # return detector.should_use_js_rendering(result)


    def _remove_noise(self, tree: HTMLParser):
        for sel in self.noise_selectors:
            for node in tree.css(sel):
                node.decompose()

    def _extract_meta(self, tree: HTMLParser) -> Dict[str, Any]:
        title = (
            (tree.css_first("title") and tree.css_first("title").text().strip()) or
            (tree.css_first('meta[property="og:title"]') and tree.css_first('meta[property="og:title"]').attrs.get("content", "")) or
            ""
        )

        description = (
            (tree.css_first('meta[name="description"]') and tree.css_first('meta[name="description"]').attrs.get("content", "")) or
            (tree.css_first('meta[property="og:description"]') and tree.css_first('meta[property="og:description"]').attrs.get("content", "")) or
            ""
        )

        language = (
            tree.css_first("html") and tree.css_first("html").attrs.get("lang", "en")
        ) or "en"

        canonical = None
        link = tree.css_first('link[rel="canonical"]')
        if link:
            canonical = link.attrs.get("href")

        return {
            "title": title,
            "description": description,
            "language": language,
            "canonical": canonical
        }


    def _extract_sections(self, tree: HTMLParser) -> List[Dict[str, Any]]:
        sections = []

        # semantic sections
        semantic_tags = ["main", "section", "article", "header", "footer", "nav", "aside"]
        nodes = []

        for tag in semantic_tags:
            nodes.extend(tree.css(tag))

        if not nodes:
            body = tree.css_first("body")
            if body:
                nodes = [body]

        # Parse nodes
        for idx, node in enumerate(nodes):
            sec = self._parse_section(node, idx)
            if sec and (sec["content"]["text"].strip() or sec["content"]["headings"]):
                sections.append(sec)

        # fallback content
        if not sections:
            body_text = tree.body.text(separator="\n", strip=True) if tree.body else ""
            sections.append({
                "id": "fallback",
                "type": "generic",
                "label": "Page Content",
                "sourceUrl": self.base_url,
                "content": {
                    "headings": [],
                    "text": body_text[:1500],
                    "links": [],
                    "images": [],
                    "lists": [],
                    "tables": []
                },
                "rawHtml": (tree.body.html[:800] if tree.body else ""),
                "truncated": True
            })

        return sections

 
    def _parse_section(self, node, idx):
        tag = getattr(node, "tag", "section")

        section_type = self._detect_section_type(tag, node)

        # Extract headings beautifully
        headings = [
            h.text(strip=True)
            for h in node.css("h1, h2, h3, h4, h5, h6")
            if h.text(strip=True)
        ]

        # Beautiful text extraction — collapse repeated whitespace
        text_content = node.text(separator="\n", strip=True)
        text_content = "\n".join(
            line.strip() for line in text_content.splitlines() if line.strip()
        )

        label = headings[0] if headings else self._generate_label(text_content)

        # Links
        links = [{
            "text": a.text(strip=True),
            "href": urljoin(self.base_url, a.attrs.get("href", ""))
        } for a in node.css("a") if a.attrs.get("href")]

        # Images
        images = [{
            "alt": img.attrs.get("alt", ""),
            "src": urljoin(self.base_url, img.attrs.get("src", ""))
        } for img in node.css("img") if img.attrs.get("src")]

        # Lists
        lists = []
        for list_node in node.css("ul, ol"):
            items = [
                li.text(strip=True)
                for li in list_node.css("li")
                if li.text(strip=True)
            ]
            if items:
                lists.append(items)

        # Tables
        tables = []
        for t in node.css("table"):
            rows = [
                [cell.text(strip=True) for cell in tr.css("td, th")]
                for tr in t.css("tr")
            ]
            if any(rows):
                tables.append(rows)

        raw_html = node.html[:1200]
        truncated = len(node.html) > 1200

        return {
            "id": f"{section_type}-{idx}",
            "type": section_type,
            "label": label,
            "sourceUrl": self.base_url,
            "content": {
                "headings": headings,
                "text": text_content,
                "links": links,
                "images": images,
                "lists": lists,
                "tables": tables
            },
            "rawHtml": raw_html,
            "truncated": truncated
        }

    def _detect_section_type(self, tag: str, node) -> str:
        tag_map = {
            "header": "hero",
            "nav": "navigation",
            "footer": "footer",
            "article": "article",
            "main": "main",
            "aside": "sidebar"
        }

        if tag in tag_map:
            return tag_map[tag]

        cls = node.attrs.get("class", "").lower()
        id_ = node.attrs.get("id", "").lower()

        keywords = {
            "hero": ["hero", "banner", "jumbotron"],
            "faq": ["faq", "questions"],
            "pricing": ["pricing", "plans"],
            "grid": ["grid", "cards", "features"]
        }

        for key, vals in keywords.items():
            if any(v in cls or v in id_ for v in vals):
                return key

        return "section"

    def _generate_label(self, text: str) -> str:
        if not text:
            return "Section"

        words = text.split()
        label = " ".join(words[:6])  # first 6 words

        # prevent ugly cut
        if len(label) > 40:
            label = label[:40].rsplit(" ", 1)[0]

        return label.strip() or "Section"
