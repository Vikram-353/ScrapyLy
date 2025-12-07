# Design Notes

## Static vs JS Fallback

### Strategy
The scraper implements a two-stage approach with intelligent fallback:

1. **First attempt: Static scraping** - Use httpx to fetch raw HTML and parse with selectolax
2. **Evaluation heuristic** - After parsing, check if the result is sufficient:
   - If no sections are found → use JS rendering
   - If total text content is less than 500 characters → use JS rendering
   - Otherwise → use static result
3. **Fallback: JS rendering** - Launch Playwright browser to render and extract content

This approach optimizes for speed (static is much faster) while ensuring comprehensive coverage of JS-heavy sites.

**Rationale:** Many sites are static or server-rendered and don't require browser automation. By attempting static first, we avoid the overhead of launching a browser for ~70% of sites.

### Strategy Field (meta.strategy)
The scraper includes a `meta.strategy` field in the response to indicate which method was used:
- `"static"` - Content was extracted using static HTML parsing
- `"js"` - Content was extracted using JavaScript rendering (Playwright)

This field helps evaluators understand the scraping approach used and verify that the static-first, JS-fallback behavior is working correctly (Stage 3 requirement).

## Wait Strategy for JS

- [x] Network idle
- [x] Fixed sleep
- [ ] Wait for selectors

### Details
When using Playwright, the scraper:
1. Navigates to the URL with `wait_until="networkidle"` - waits for no network activity for 500ms
2. Adds a 2-second fixed sleep after page load to allow any remaining JS to execute
3. For each interaction (click, scroll), adds a 1-2 second pause to allow content to load

This hybrid approach balances reliability with performance. Pure network idle can be unreliable on sites with long-polling or websockets, while fixed sleep alone may be too short for some sites.

## Click & Scroll Strategy

### Click flows implemented

**1. Tab clicks:**
- Searches for common tab selectors: `[role="tab"]`, `button[aria-controls]`, `.tab`, `[data-tab]`
- Clicks up to 3 tabs per page to reveal hidden content
- Waits 1 second between clicks for content to render

**2. Load more clicks:**
- Searches for common button patterns:
  - Text-based: "Load more", "Show more", "View more"
  - Class-based: `[class*="load-more"]`, `[class*="show-more"]`
- Attempts to click up to 2 times (reaching depth 3 including initial load)
- Stops if button is no longer present

### Scroll / pagination approach

**1. Pagination links (preferred):**
- Searches for "Next" buttons/links with various selectors
- Follows pagination links up to 5 times (ensures depth ≥ 3 as required)
- Records each page URL in interactions.pages
- Ensures at least 3 pages are visited for interaction-heavy pages (Stage 4 requirement)

**2. Infinite scroll (fallback):**
- Scrolls to bottom of page
- Waits 2 seconds for content to load
- Checks if page height increased
- Repeats up to 5 times (ensures scrolls ≥ 2 as required)
- Stops if height doesn't change (no more content)

### Stop conditions
- **Max depth:** Up to 5 pages/loads (ensures minimum depth ≥ 3 as required)
- **Timeout:** 30 seconds per page load
- **No more content:** Button disappears or page height unchanged
- **Error threshold:** Stops after first failed click/scroll attempt

### Stage 4 Requirements Compliance
- **interactions.clicks**: Contains at least one selector/description for meaningful clicks
- **interactions.scrolls**: ≥ 2 when scrolling is needed
- **interactions.pages**: Contains at least 3 visited page URLs for interaction-heavy pages (depth ≥ 3)

## Section Grouping & Labels

### How sections are grouped

The parser uses a semantic HTML approach:

1. **Primary strategy:** Find HTML5 landmark elements
   - `<header>`, `<nav>`, `<main>`, `<section>`, `<article>`, `<aside>`, `<footer>`
   - Each landmark becomes a separate section

2. **Fallback strategy:** If no landmarks found
   - Use `<body>` as single section
   - Create a "fallback" section with all page content

3. **Content extraction:** For each section, extract:
   - Headings (h1-h3)
   - All text content
   - Links (converted to absolute URLs)
   - Images (with src and alt)
   - Lists (ul/ol with li items)
   - Tables (as 2D arrays)

### How section type and label are derived

**Type determination (priority order):**
1. Direct tag mapping: `header → hero`, `nav → nav`, `footer → footer`
2. Class/ID inspection:
   - Contains "hero" or "banner" → `hero`
   - Contains "faq" → `faq`
   - Contains "pricing" or "price" → `pricing`
   - Contains "grid" or "cards" → `grid`
3. Content heuristics:
   - Has multiple lists → `list`
4. Default → `section`

**Label generation:**
1. **Preferred:** Use first heading (h1-h3) found in section
2. **Fallback:** Take first 5-7 words of section text content
3. **Truncate:** If label exceeds 50 characters, trim at word boundary
4. **Ultimate fallback:** Use "Section" if no content available

This approach prioritizes semantic meaning while providing sensible fallbacks.

## Noise Filtering & Truncation

### What is filtered out

The scraper removes common overlay elements before parsing:

**Selectors used:**
- Cookie banners: `[id*="cookie"]`, `[class*="cookie"]`
- GDPR notices: `[id*="gdpr"]`, `[class*="gdpr"]`
- Modals: `[class*="modal"]`, `[role="dialog"]`
- Popups: `[class*="popup"]`
- Newsletter overlays: `[class*="newsletter"]`

**Timing:** Noise filtering occurs after HTML is loaded but before section parsing.

**Rationale:** These elements:
- Obscure meaningful content
- Are typically not part of the page's core information
- Add clutter to the extracted data
- May interfere with click/scroll interactions

### How rawHtml is truncated

**Strategy:**
1. Take the outer HTML of each section element
2. Limit to first 1,000 characters
3. Set `truncated: true` if original length exceeds limit
4. Set `truncated: false` otherwise

**Rationale:**
- Full HTML can be extremely large (MBs for complex sections)
- 1,000 characters provides enough context for debugging/inspection
- Boolean flag allows consumers to know if they're seeing partial data
- Keeps JSON response size manageable

**Example:**
```python
raw_html = node.html[:1000]
truncated = len(node.html) > 1000
```

## Additional Design Decisions

### URL Handling
- All relative URLs (links, images) are converted to absolute using `urljoin()`
- Only http(s) schemes are accepted; others return 400 error
- URL validation uses Pydantic's `HttpUrl` type for safety

### Error Philosophy
- Never crash - always return partial data when possible
- Errors are collected in `errors[]` array with message and phase
- Phase categorization: `fetch`, `render`, `parse`
- Allows debugging while preserving usable data

### Concurrency
- Currently synchronous (one scrape at a time)
- Could be enhanced with async queue for production use
- Playwright cleanup is guaranteed via try/finally blocks

### Parser Choice
- selectolax over BeautifulSoup for 5-10x speed improvement
- Playwright over Selenium for better modern JS support
- httpx over requests for native async support (future-ready)
