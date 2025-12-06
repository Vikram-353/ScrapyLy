from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeout
from typing import Dict, Any, List
from urllib.parse import urljoin
from scraper.parser import PageParser


class JSScraper:
    def __init__(self, timeout: int = 30000):
        self.timeout = timeout  # FIX: Added missing initialization
        self.max_depth = 5
        self.scroll_pause = 2000  # FIX: Added missing initialization

    async def scrape(self, url: str) -> Dict[str, Any]:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = await context.new_page()

            errors, clicks, pages = [], [], [url]
            scrolls = 0
            all_sections = []  # FIX: Accumulate sections from all pages

            try:
                await page.goto(url, wait_until="networkidle", timeout=self.timeout)
                await page.wait_for_timeout(2000)

                # Tabs and UI clicks (non-pagination)
                clicks.extend(await self._handle_clicks(page))

                # Parse initial page
                html = await page.content()
                parser = PageParser(url)
                initial_result = parser.parse(html)
                all_sections.extend(initial_result.get("sections", []))

                # Pagination OR Infinite Scroll
                pagination_clicks, new_pages = await self._handle_pagination(page, url)
                scrolls += pagination_clicks
                pages.extend(new_pages)

                # FIX: Accumulate sections from paginated pages
                for page_url in new_pages:
                    try:
                        await page.goto(page_url, wait_until="networkidle", timeout=self.timeout)
                        await page.wait_for_timeout(1500)
                        html = await page.content()
                        page_result = parser.parse(html)
                        all_sections.extend(page_result.get("sections", []))
                    except Exception as e:
                        errors.append({
                            "phase": "pagination",
                            "message": f"Failed to scrape {page_url}: {str(e)}"
                        })

                # Use the last result but merge all sections
                result = initial_result
                result["sections"] = all_sections
                result["interactions"] = {
                    "clicks": clicks,
                    "scrolls": scrolls,
                    "pages": pages
                }
                result["errors"] = errors

            except PlaywrightTimeout as e:
                errors.append({"phase": "render", "message": str(e)})
                html = await page.content()
                result = PageParser(url).parse(html)
                result["sections"] = all_sections if all_sections else result.get("sections", [])
                result["interactions"] = {
                    "clicks": clicks,
                    "scrolls": scrolls,
                    "pages": pages
                }
                result["errors"] = errors

            except Exception as e:
                errors.append({"phase": "render", "message": str(e)})
                result = PageParser(url).parse("<html></html>")
                result["interactions"] = {
                    "clicks": clicks,
                    "scrolls": scrolls,
                    "pages": pages
                }
                result["errors"] = errors

            finally:
                await browser.close()

            return result

    async def _handle_clicks(self, page: Page) -> List[str]:
        clicks = []
        tab_selectors = [
            '[role="tab"]',
            'button[aria-controls]',
            '[data-tab]'
        ]

        for selector in tab_selectors:
            try:
                items = await page.query_selector_all(selector)
                for idx, el in enumerate(items[:3]):
                    try:
                        await el.click(timeout=2000)
                        await page.wait_for_timeout(700)
                        clicks.append(f"{selector}[{idx}]")
                    except:
                        pass
            except:
                pass

        return clicks

    async def _handle_pagination(self, page: Page, base_url: str):
        """FIX: Handle pagination with proper navigation and URL resolution"""
        total_clicks = 0
        visited_pages = []

        pagination_selectors = [
            "a.morelink",       # Hacker News
            "a[rel='next']",
            "a[aria-label*='next' i]",
            "a[aria-label*='more' i]",
            "button:has-text('Next')",
            "button:has-text('More')",
            ".pagination a:has-text('Next')",
            ".pagination a:has-text('→')",
            "[class*='next']",
            "[class*='pagination'] a:last-child"
        ]

        # Try pagination first
        for depth in range(self.max_depth):
            clicked = False

            for selector in pagination_selectors:
                try:
                    btn = await page.query_selector(selector)
                    if not btn:
                        continue

                    # FIX: Get full URL and check if already visited
                    href = await btn.get_attribute("href")
                    if href:
                        full_url = urljoin(base_url, href)
                        if full_url in visited_pages or full_url == base_url:
                            continue
                        visited_pages.append(full_url)
                    else:
                        # Button might not have href, try clicking anyway
                        pass

                    # FIX: Wait for navigation after click
                    async with page.expect_navigation(timeout=5000, wait_until="networkidle"):
                        await btn.click(timeout=3000)
                    
                    await page.wait_for_timeout(2000)  # Extra wait for content to render

                    total_clicks += 1
                    clicked = True
                    break
                except Exception as e:
                    # If navigation fails, try without navigation wait
                    try:
                        await btn.click(timeout=3000)
                        await page.wait_for_load_state("networkidle", timeout=5000)
                        await page.wait_for_timeout(2000)
                        total_clicks += 1
                        clicked = True
                        break
                    except:
                        pass

            if not clicked:
                break

        if total_clicks > 0:
            return total_clicks, visited_pages

        # FIX: If no pagination → infinite scroll with better handling
        for _ in range(self.max_depth):
            try:
                prev_height = await page.evaluate("document.body.scrollHeight")
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                
                # FIX: Wait for network requests after scroll (for lazy loading)
                try:
                    await page.wait_for_load_state("networkidle", timeout=3000)
                except:
                    pass
                
                await page.wait_for_timeout(self.scroll_pause)
                
                new_height = await page.evaluate("document.body.scrollHeight")

                if new_height == prev_height:
                    # Try scrolling a bit more to trigger lazy loaders
                    await page.evaluate("window.scrollBy(0, 100)")
                    await page.wait_for_timeout(1000)
                    final_height = await page.evaluate("document.body.scrollHeight")
                    if final_height == new_height:
                        break

                total_clicks += 1
            except Exception as e:
                break

        return total_clicks, visited_pages
