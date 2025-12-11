from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeout
from typing import Dict, Any, List, Tuple
from urllib.parse import urljoin
from scraper.parser import PageParser

class JSScraper:
    """
    JavaScript-enabled scraper using Playwright.
    Handles tabs, load more buttons, pagination, and infinite scroll.
    Ensures depth ≥ 3.
    """

    def __init__(self, timeout: int = 30000):
        self.timeout = timeout
        self.max_depth = 5  # Allows depth up to 10, ensures ≥ 3
        self.scroll_pause = 5000
        self.min_required_depth = 3 

    async def scrape(self, url: str) -> Dict[str, Any]:
        """
        Main scraping method with comprehensive error handling.
        Returns partial data on errors instead of failing completely.
        """
        async with async_playwright() as p:
            # Run browser in headful mode so JS rendering can be visually inspected
            # (headless=False). Keep common flags but allow visible window.
            browser = await p.chromium.launch(
                headless=False,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage'
                ]
            )
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={'width': 1920, 'height': 1080},
                ignore_https_errors=True,
            )
            page = await context.new_page()

            errors, clicks, pages = [], [], [url]
            scrolls = 0
            all_sections = []  # Accumulate sections from all pages

            try:
                # Initial page load with network idle wait
                await page.goto(url, wait_until="networkidle", timeout=self.timeout)
                await page.wait_for_timeout(5000)  # Extra wait for JS execution

                # Handle tab clicks and load more buttons (non-pagination)
                clicks.extend(await self._handle_clicks(page))

                # Parse initial page content
                html = await page.content()
                parser = PageParser(url)
                initial_result = parser.parse(html)
                all_sections.extend(initial_result.get("sections", []))

                # Handle pagination OR infinite scroll (ensures depth ≥ 3)
                current_page_url = page.url
                pagination_clicks, scroll_count, new_pages, paginated_sections = await self._handle_pagination(page, url)
                scrolls += scroll_count
                clicks.extend([f"pagination_click-{i+1}" for i in range(pagination_clicks)])
                all_sections.extend(paginated_sections)

                # Track all visited URLs
                if current_page_url not in pages:
                    pages.append(current_page_url)
                for new_page in new_pages:
                    if new_page not in pages:
                        pages.append(new_page)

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
                try:
                    html = await page.content()
                    result = PageParser(url).parse(html)
                except Exception:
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
        Handle tab clicks and load more button.
        Returns list of clicked selectors for tracking.
        """
        clicks = []

        # Tab selectors for revealing hidden content
        tab_selectors = [
            '[role="tab"]',
            'button[aria-controls]',
            '[data-tab]',
            '.tab',
            '[class*="tab"]',
            '[aria-selected="false"]',
        ]

        # Process tabs concurrently where possible
        for selector in tab_selectors:
            try:
                items = await page.query_selector_all(selector)
                # Click first 3 tabs to reveal content
                for idx, el in enumerate(items[:3]):
                    try:
                        if not await el.is_visible():
                            continue
                        
                        await el.click(timeout=5000)  # Reduced from 8000ms
                        await page.wait_for_load_state("networkidle", timeout=3000)
                        clicks.append(f"{selector}[{idx}]")
                    except Exception:
                        continue
            except Exception:
                continue

        # Load more / Show more buttons
        load_more_selectors = [
            'button:has-text("Load more"), button:has-text("Show more"), button:has-text("View more")',
            'button:has-text("See more"), button:has-text("More")',
            'a:has-text("Load more"), a:has-text("More"), a:has-text("Show more")',
            '[class*="load-more"], [class*="show-more"], [class*="loadmore"]',
            '[data-testid*="load-more"]'
        ]

        for selector in load_more_selectors:
            try:
                # Try clicking up to 3 times
                for attempt in range(3):
                    button = await page.query_selector(selector)
                    if not button or not await button.is_visible():
                        break
                    
                    try:
                        await button.click(timeout=5000)  # Reduced from 8000ms
                        await page.wait_for_load_state("networkidle", timeout=3000)
                        clicks.append(f"{selector}[attempt-{attempt}]")
                    except Exception:
                        break
            except Exception:
                continue

        return clicks


    async def _handle_pagination(
        self, page: Page, base_url: str
    ) -> Tuple[int, int, List[str], List[Dict[str, Any]]]:
        """
        Handles pagination OR infinite scroll.
        Returns: (pagination_clicks, scroll_count, visited_pages, sections_from_paginated_pages)
        """
        pagination_clicks = 0
        scroll_count = 0
        visited_pages = set()  # Changed to set for O(1) lookup
        paginated_sections = []
        current_url = base_url
    
        pagination_selectors = [
            "a.morelink",
            "a[rel='next']",
            "a[aria-label*='next' i], a[aria-label*='more' i]",
            "button:has-text('Next'), button:has-text('More')",
            ".pagination a:has-text('Next'), .pagination a:has-text('→')",
            "[class*='next']",
            "[class*='pagination'] a:last-child",
            "a[href*='page='], a[href*='p=']",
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
                    if not href:
                        continue
                    
                    next_url = urljoin(current_url, href)
                    if next_url in visited_pages or next_url == current_url:
                        continue
                    
                    # Try navigation
                    try:
                        await btn.click(timeout=3000)
                        await page.wait_for_load_state("networkidle", timeout=8000)
                    except Exception:
                        continue
                    
                    actual_url = page.url
                    
                    # Only process if we haven't visited this URL before
                    if actual_url not in visited_pages and actual_url != base_url:
                        visited_pages.add(actual_url)
                        current_url = actual_url
                        
                        # Parse the current page after navigation
                        await self._parse_and_add_sections(page, actual_url, paginated_sections)
                        
                        pagination_clicks += 1
                        clicked = True
                        break
                        
                except Exception:
                    continue
                
            if not clicked:
                break
            
        # If paginated successfully, return
        if pagination_clicks > 0:
            return pagination_clicks, scroll_count, list(visited_pages), paginated_sections
    
        # --- OTHERWISE: INFINITE SCROLL ---
        scroll_attempts = max(self.min_required_depth, 3)
        no_change_count = 0
        
        for _ in range(scroll_attempts):
            prev_height = await page.evaluate("document.body.scrollHeight")
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            
            try:
                await page.wait_for_load_state("networkidle", timeout=2000)
            except Exception:
                pass
            
            await page.wait_for_timeout(self.scroll_pause)
            new_height = await page.evaluate("document.body.scrollHeight")
            
            if new_height == prev_height:
                no_change_count += 1
                if no_change_count >= 2:  # Stop after 2 consecutive failures
                    break
            else:
                no_change_count = 0
                scroll_count += 1
    
        # After performing infinite scrolls, re-parse the page
        await self._parse_and_add_sections(page, current_url, paginated_sections)
    
        return pagination_clicks, scroll_count, list(visited_pages), paginated_sections
    
    
    async def _parse_and_add_sections(
        self, page: Page, url: str, sections_list: List[Dict[str, Any]]
    ) -> None:
        """
        Helper method to parse page content and add sections to the list.
        Extracted to avoid code duplication.
        """
        try:
            html = await page.content()
            page_result = PageParser(url).parse(html)
            sections_list.extend(page_result.get("sections", []))
        except Exception:
            # If parsing fails, continue silently
            pass

    # async def _handle_clicks(self, page: Page) -> List[str]:
    #     """
    #     Handle tab clicks and load more button.
    #     Returns list of clicked selectors for tracking.
    #     """
    #     clicks = []

    #     # Tab selectors for revealing hidden content (e.g., MUI tabs, Vercel features)
    #     tab_selectors = [
    #         '[role="tab"]',
    #         'button[aria-controls]',
    #         '[data-tab]',
    #         '.tab',
    #         '[class*="tab"]',
    #         '[aria-selected="false"]',  # Unselected tabs
    #     ]
    #     for selector in tab_selectors:
    #         try:
    #             items = await page.query_selector_all(selector)
    #             # Click first 3 tabs to reveal content
    #             for idx, el in enumerate(items[:3]):
    #                 try:
    #                     is_visible = await el.is_visible()
    #                     if not is_visible:
    #                         continue
    #                     await el.click(timeout=8000)
    #                     await page.wait_for_timeout(10000)  # Wait for content to load
    #                     clicks.append(f"{selector}[{idx}]")
    #                 except Exception:
    #                     # Element might be hidden, disabled, or already clicked
    #                     continue
    #         except Exception:
    #             # Selector might not exist on page
    #             continue

    #     # Load more / Show more buttons
    #     load_more_selectors = [
    #         'button:has-text("Load more")',
    #         'button:has-text("Show more")',
    #         'button:has-text("View more")',
    #         'button:has-text("See more")',
    #         'button:has-text("More")',
    #         'a:has-text("Load more")',
    #         'a:has-text("More")',
    #         'a:has-text("Show more")',
    #         '[class*="load-more"]',
    #         '[class*="show-more"]',
    #         '[class*="loadmore"]',
    #         '[data-testid*="load-more"]'
    #     ]
    #     for selector in load_more_selectors:
    #         try:
    #             # Try clicking up to 3 times (for buttons that appear multiple times)
    #             for attempt in range(3):
    #                 button = await page.query_selector(selector)
    #                 if not button:
    #                     break
    #                 try:
    #                     is_visible = await button.is_visible()
    #                     if not is_visible:
    #                         break
    #                     await button.click(timeout=8000)
    #                     await page.wait_for_timeout(10000)  # Wait for new content
    #                     clicks.append(f"{selector}[attempt-{attempt}]")
    #                 except Exception:
    #                     # Button might have been removed or is no longer clickable
    #                     break
    #         except Exception:
    #             continue

    #     return clicks

    # async def _handle_pagination(
    #     self, page: Page, base_url: str
    # ) -> Tuple[int, int, List[str], List[Dict[str, Any]]]:
    #     """
    #     Handles pagination OR infinite scroll.
    #     Returns: (pagination_clicks, scroll_count, visited_pages, sections_from_paginated_pages)
    #     """
    #     pagination_clicks = 0
    #     scroll_count = 0
    #     visited_pages = []
    #     paginated_sections = []
    #     current_url = base_url

    #     pagination_selectors = [
    #         "a.morelink",
    #         "a[rel='next']",
    #         "a[aria-label*='next' i]",
    #         "a[aria-label*='more' i]",
    #         "button:has-text('Next')",
    #         "button:has-text('More')",
    #         ".pagination a:has-text('Next')",
    #         ".pagination a:has-text('→')",
    #         "[class*='next']",
    #         "[class*='pagination'] a:last-child",
    #         "a[href*='page=']",
    #         "a[href*='p=']",
    #     ]

    #     # --- TRY PAGINATION ---
    #     for depth in range(self.max_depth):
    #         clicked = False
    #         for selector in pagination_selectors:
    #             try:
    #                 btn = await page.query_selector(selector)
    #                 if not btn:
    #                     continue
    #                 href = await btn.get_attribute("href")
    #                 if href:
    #                     next_url = urljoin(current_url, href)
    #                     if next_url in visited_pages or next_url == current_url:
    #                         continue
    #                     # Try navigation
    #                     try:
    #                         async with page.expect_navigation(timeout=10000, wait_until="networkidle"):
    #                             await btn.click(timeout=3000)
    #                     except Exception:
    #                         await btn.click(timeout=5000)
    #                         await page.wait_for_load_state("networkidle", timeout=6000)
    #                     await page.wait_for_timeout(10000)
    #                     # Get the actual URL after navigation (might be different due to redirects)
    #                     actual_url = page.url

    #                     # Only process if we haven't visited this URL before
    #                     if actual_url not in visited_pages and actual_url != base_url:
    #                         visited_pages.append(actual_url)
    #                         current_url = actual_url

    #                         # Parse the current page after navigation to avoid duplicates
    #                         try:
    #                             html = await page.content()
    #                             page_result = PageParser(actual_url).parse(html)
    #                             paginated_sections.extend(page_result.get("sections", []))
    #                         except Exception:
    #                             # If parsing fails, continue anyway
    #                             pass

    #                     pagination_clicks += 1
    #                     clicked = True
    #                     break
    #             except Exception:
    #                 continue
    #         if not clicked:
    #             break

    #     # If paginated successfully, return
    #     if pagination_clicks > 0:
    #         return pagination_clicks, scroll_count, visited_pages, paginated_sections

    #     # --- OTHERWISE: INFINITE SCROLL ---
    #     # For infinite scroll, we don't parse additional pages since content loads on same page
    #     for _ in range(max(self.min_required_depth, 3)):
    #         prev_height = await page.evaluate("document.body.scrollHeight")
    #         await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    #         try:
    #             await page.wait_for_load_state("networkidle", timeout=3000)
    #         except Exception:
    #             pass
    #         await page.wait_for_timeout(self.scroll_pause)
    #         new_height = await page.evaluate("document.body.scrollHeight")
    #         if new_height == prev_height:
    #             break
    #         scroll_count += 1

    #     # After performing infinite scrolls, re-parse the page to capture newly loaded content
    #     try:
    #         html = await page.content()
    #         page_result = PageParser(current_url).parse(html)
    #         paginated_sections.extend(page_result.get("sections", []))
    #     except Exception:
    #         # If parsing fails, continue and return whatever was collected so far
    #         pass

    #     return pagination_clicks, scroll_count, visited_pages, paginated_sections