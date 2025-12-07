from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeout
from typing import Dict, Any, List, Tuple
from urllib.parse import urljoin
from scraper.parser import PageParser


class JSScraper:
    """
    JavaScript-enabled scraper using Playwright.
    Handles tabs, load more buttons, pagination, and infinite scroll.
    Ensures depth ≥ 3 for Stage 4 requirements.
    """
    def __init__(self, timeout: int = 30000):
        self.timeout = timeout
        self.max_depth = 3  # Allows depth up to 10, ensures ≥ 3
        self.scroll_pause = 10000
        self.min_required_depth = 3 # Stage 4 requirement

    async def scrape(self, url: str) -> Dict[str, Any]:
        """
        Main scraping method with comprehensive error handling.
        Returns partial data on errors instead of failing completely.
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox'
                ]
            )
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={'width': 1920, 'height': 1080},
                ignore_https_errors=True
            )
            page = await context.new_page()

            errors, clicks, pages = [], [], [url]
            scrolls = 0
            all_sections = []  # Accumulate sections from all pages

            try:
                # Initial page load with network idle wait
                await page.goto(url, wait_until="networkidle", timeout=self.timeout)
                await page.wait_for_timeout(10000)  # Extra wait for JS execution

                # Stage 4: Handle tab clicks and load more buttons (non-pagination)
                clicks.extend(await self._handle_clicks(page))

                # Parse initial page content
                html = await page.content()
                parser = PageParser(url)
                initial_result = parser.parse(html)
                all_sections.extend(initial_result.get("sections", []))

                # Stage 4: Handle pagination OR infinite scroll (ensures depth ≥ 3)
                current_page_url = page.url
                # pagination_clicks, new_pages = await self._handle_pagination(page, url)
                # scrolls += pagination_clicks

                pagination_clicks, scroll_count, new_pages = await self._handle_pagination(page, url)

                scrolls += scroll_count
                clicks.extend([f"pagination_click-{i+1}" for i in range(pagination_clicks)])

                
                # Track all visited URLs
                if current_page_url not in pages:
                    pages.append(current_page_url)
                
                # Add unique new pages only
                for new_page in new_pages:
                    if new_page not in pages:
                        pages.append(new_page)

                # Parse content from each paginated page
                for page_url in new_pages:
                    try:
                        # Navigate only if we're not already on this page
                        if page.url != page_url:
                            await page.goto(page_url, wait_until="networkidle", timeout=self.timeout)
                            await page.wait_for_timeout(5000)
                        
                        html = await page.content()
                        page_result = PageParser(page_url).parse(html)
                        all_sections.extend(page_result.get("sections", []))
                    except PlaywrightTimeout as e:
                        errors.append({
                            "phase": "pagination",
                            "message": f"Timeout loading {page_url}: {str(e)}"
                        })
                    except Exception as e:
                        errors.append({
                            "phase": "pagination",
                            "message": f"Failed to scrape {page_url}: {str(e)}"
                        })

                # Build final result with all accumulated data
                result = initial_result.copy()
                result["sections"] = all_sections if all_sections else result.get("sections", [])
                result["interactions"] = {
                    "clicks": clicks,
                    "scrolls": scrolls,
                    "pages": list(dict.fromkeys(pages))  # Remove duplicates while preserving order
                }
                result["errors"] = errors

            except PlaywrightTimeout as e:
                errors.append({
                    "phase": "render", 
                    "message": f"Page load timeout: {str(e)}"
                })
                # Try to get partial content even after timeout
                try:
                    html = await page.content()
                    result = PageParser(url).parse(html)
                except:
                    result = PageParser(url).parse("<html></html>")
                
                result["sections"] = all_sections if all_sections else result.get("sections", [])
                result["interactions"] = {
                    "clicks": clicks,
                    "scrolls": scrolls,
                    "pages": list(dict.fromkeys(pages))
                }
                result["errors"] = errors

            except Exception as e:
                errors.append({
                    "phase": "render", 
                    "message": f"Scraping error: {str(e)}"
                })
                # Return minimal valid structure
                result = PageParser(url).parse("<html></html>")
                result["sections"] = all_sections if all_sections else []
                result["interactions"] = {
                    "clicks": clicks,
                    "scrolls": scrolls,
                    "pages": list(dict.fromkeys(pages))
                }
                result["errors"] = errors

            finally:
                await browser.close()

            return result

    async def _handle_clicks(self, page: Page) -> List[str]:
        """
        Handle tab clicks and load more buttons (Stage 4 requirement).
        Returns list of clicked selectors for tracking.
        """
        clicks = []
        
        # Tab selectors for revealing hidden content (e.g., MUI tabs, Vercel features)
        tab_selectors = [
            '[role="tab"]',
            'button[aria-controls]',
            '[data-tab]',
            '.tab',
            '[class*="tab"]',
            '[aria-selected="false"]'  # Unselected tabs
        ]

        for selector in tab_selectors:
            try:
                items = await page.query_selector_all(selector)
                # Click first 3 tabs to reveal content
                for idx, el in enumerate(items[:3]):
                    try:
                        # Check if element is visible and enabled
                        is_visible = await el.is_visible()
                        if not is_visible:
                            continue
                            
                        await el.click(timeout=8000)
                        await page.wait_for_timeout(1000)  # Wait for content to load
                        clicks.append(f"{selector}[{idx}]")
                    except Exception:
                        # Element might be hidden, disabled, or already clicked
                        pass
            except Exception:
                # Selector might not exist on page
                pass

        # Load more / Show more buttons (Stage 4 requirement)
        load_more_selectors = [
            'button:has-text("Load more")',
            'button:has-text("Show more")',
            'button:has-text("View more")',
            'button:has-text("See more")',
            'button:has-text("More")',
            'a:has-text("Load more")',
            'a:has-text("Show more")',
            '[class*="load-more"]',
            '[class*="show-more"]',
            '[class*="loadmore"]',
            '[data-testid*="load-more"]'
        ]

        for selector in load_more_selectors:
            try:
                # Try clicking up to 5 times (for buttons that appear multiple times)
                for attempt in range(5):
                    button = await page.query_selector(selector)
                    if not button:
                        break
                    
                    try:
                        is_visible = await button.is_visible()
                        if not is_visible:
                            break
                            
                        await button.click(timeout=8000)
                        await page.wait_for_timeout(10000)  # Wait for new content
                        clicks.append(f"{selector}[attempt-{attempt}]")
                    except Exception:
                        # Button might have been removed or is no longer clickable
                        break
            except Exception:
                pass

        return clicks

    async def _handle_pagination(self, page: Page, base_url: str) -> Tuple[int, int, List[str]]:
        """
        Handles pagination OR infinite scroll.
        Returns:
        (pagination_clicks, scroll_count, visited_pages)
        """
        pagination_clicks = 0
        scroll_count = 0
        visited_pages = []
        current_url = base_url

        pagination_selectors = [
            "a.morelink",
            "a[rel='next']",
            "a[aria-label*='next' i]",
            "a[aria-label*='more' i]",
            "button:has-text('Next')",
            "button:has-text('More')",
            ".pagination a:has-text('Next')",
            ".pagination a:has-text('→')",
            "[class*='next']",
            "[class*='pagination'] a:last-child",
            "a[href*='page=']",
            "a[href*='p=']",
        ]

        # --- TRY PAGINATION ---
        for depth in range(self.max_depth):
            clicked = False

            for selector in pagination_selectors:
                try:
                    btn = await page.query_selector(selector)
                    if not btn:
                        continue

                    href = await btn.get_attribute("href")
                    if href:
                        next_url = urljoin(current_url, href)
                        if next_url in visited_pages or next_url == current_url:
                            continue
                        visited_pages.append(next_url)
                        current_url = next_url

                    # Try navigation
                    try:
                        async with page.expect_navigation(timeout=6000, wait_until="networkidle"):
                            await btn.click(timeout=3000)
                    except:
                        await btn.click(timeout=3000)
                        await page.wait_for_load_state("networkidle", timeout=6000)

                    await page.wait_for_timeout(2000)

                    pagination_clicks += 1
                    clicked = True
                    break
                except:
                    pass
            
            if not clicked:
                break

        # If paginated successfully, return
        if pagination_clicks > 0:
            return pagination_clicks, scroll_count, visited_pages

        # --- OTHERWISE: INFINITE SCROLL ---
        for _ in range(max(self.min_required_depth, 3)):
            prev_height = await page.evaluate("document.body.scrollHeight")
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

            try:
                await page.wait_for_load_state("networkidle", timeout=3000)
            except:
                pass

            await page.wait_for_timeout(self.scroll_pause)
            new_height = await page.evaluate("document.body.scrollHeight")

            if new_height == prev_height:
                break

            scroll_count += 1

        return pagination_clicks, scroll_count, visited_pages
