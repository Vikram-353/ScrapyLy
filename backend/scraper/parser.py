from selectolax.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from typing import Dict, List, Any

class PageParser:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.noise_selectors = [
            '[id*="cookie"]', '[class*="cookie"]',
            '[id*="gdpr"]', '[class*="gdpr"]',
            '[class*="modal"]', '[class*="popup"]',
            '[class*="newsletter"]', '[role="dialog"]'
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
                "pages": [self.base_url]
            },
            "errors": []
        }

    def should_use_js_rendering(self, result: Dict[str, Any]) -> bool:
        if not result.get("sections"):
            return True

        total_text = sum(len(s.get("content", {}).get("text", "")) for s in result["sections"])
        if total_text < 50000:
            return True

        return False

    def _remove_noise(self, tree: HTMLParser):
        for selector in self.noise_selectors:
            nodes = tree.css(selector)
            for node in nodes:
                node.decompose()

    def _extract_meta(self, tree: HTMLParser) -> Dict[str, Any]:
        title = ""
        title_node = tree.css_first("title")
        if title_node:
            title = title_node.text().strip()
        else:
            og_title = tree.css_first('meta[property="og:title"]')
            if og_title:
                title = og_title.attributes.get("content", "")

        description = ""
        desc_node = tree.css_first('meta[name="description"]')
        if desc_node:
            description = desc_node.attributes.get("content", "")
        else:
            og_desc = tree.css_first('meta[property="og:description"]')
            if og_desc:
                description = og_desc.attributes.get("content", "")

        language = ""
        html_node = tree.css_first("html")
        if html_node:
            language = html_node.attributes.get("lang", "en")

        canonical = None
        canonical_node = tree.css_first('link[rel="canonical"]')
        if canonical_node:
            canonical = canonical_node.attributes.get("href", None)

        return {
            "title": title,
            "description": description,
            "language": language or "en",
            "canonical": canonical
        }

    def _extract_sections(self, tree: HTMLParser) -> List[Dict[str, Any]]:
        """Extract sections ensuring at least one has non-empty content.text (Stage 2 requirement)."""
        sections = []

        landmarks = ["header", "nav", "main", "section", "article", "aside", "footer"]
        section_nodes = []

        for landmark in landmarks:
            nodes = tree.css(landmark)
            section_nodes.extend(nodes)

        if not section_nodes:
            body = tree.css_first("body")
            if body:
                section_nodes = [body]

        for idx, node in enumerate(section_nodes):
            section = self._parse_section(node, idx)
            if section and (section["content"]["text"] or section["content"]["headings"]):
                sections.append(section)

        # Ensure at least one section has non-empty text content (Stage 2 requirement)
        has_text_content = any(
            s.get("content", {}).get("text", "").strip() 
            for s in sections
        )

        if not sections or not has_text_content:
            # Create fallback section with text content
            body_text = tree.body.text(strip=True) if tree.body else ""
            sections.append({
                "id": "fallback-0",
                "type": "unknown",
                "label": "Page Content",
                "sourceUrl": self.base_url,
                "content": {
                    "headings": [],
                    "text": body_text[:1000] if body_text else "No content extracted",
                    "links": [],
                    "images": [],
                    "lists": [],
                    "tables": []
                },
                "rawHtml": str(tree.body)[:500] if tree.body else "",
                "truncated": True
            })

        return sections

    def _parse_section(self, node, idx: int) -> Dict[str, Any]:
        tag_name = node.tag if hasattr(node, 'tag') else 'section'

        section_type = self._determine_section_type(tag_name, node)

        headings = []
        for h_tag in ["h1", "h2", "h3","h4","h5","h6"]:
            h_nodes = node.css(h_tag)
            for h_node in h_nodes:
                text = h_node.text(strip=True)
                if text:
                    headings.append(text)

        text_content = node.text(strip=True)

        label = headings[0] if headings else self._generate_label(text_content)

        links = []
        for a_node in node.css("a"):
            href = a_node.attributes.get("href", "")
            text = a_node.text(strip=True)
            if href:
                absolute_url = urljoin(self.base_url, href)
                links.append({"text": text, "href": absolute_url})

        images = []
        for img_node in node.css("img"):
            src = img_node.attributes.get("src", "")
            alt = img_node.attributes.get("alt", "")
            if src:
                absolute_url = urljoin(self.base_url, src)
                images.append({"src": absolute_url, "alt": alt})

        lists = []
        for ul_node in node.css("ul, ol"):
            list_items = []
            for li_node in ul_node.css("li"):
                item_text = li_node.text(strip=True)
                if item_text:
                    list_items.append(item_text)
            if list_items:
                lists.append(list_items)

        tables = []
        for table_node in node.css("table"):
            rows = []
            for tr_node in table_node.css("tr"):
                cells = []
                for td_node in tr_node.css("td, th"):
                    cells.append(td_node.text(strip=True))
                if cells:
                    rows.append(cells)
            if rows:
                tables.append(rows)

        raw_html = node.html[:1000]
        truncated = len(node.html) > 1000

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

    def _determine_section_type(self, tag_name: str, node) -> str:
        type_map = {
            "header": "hero",
            "nav": "nav",
            "footer": "footer",
            "main": "section",
            "article": "section",
            "aside": "section"
        }

        if tag_name in type_map:
            return type_map[tag_name]

        classes = node.attributes.get("class", "").lower()
        ids = node.attributes.get("id", "").lower()

        if "hero" in classes or "hero" in ids or "banner" in classes:
            return "hero"
        if "faq" in classes or "faq" in ids:
            return "faq"
        if "pricing" in classes or "pricing" in ids or "price" in classes:
            return "pricing"
        if "grid" in classes or "cards" in classes:
            return "grid"

        ul_nodes = node.css("ul, ol")
        if ul_nodes and len(list(ul_nodes)) > 2:
            return "list"

        return "section"

    def _generate_label(self, text: str) -> str:
        words = text.split()[:7]
        label = " ".join(words)
        if len(label) > 50:
            label = label[:50].rsplit(" ", 1)[0]
        return label or "Section"
