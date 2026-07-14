import asyncio
import os
import logging
from playwright.async_api import async_playwright

logger = logging.getLogger(__name__)

# A realistic browser User-Agent to avoid bot-blocking by modern websites
REAL_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0.0.0 Safari/537.36"
)

async def take_screenshot(url: str, save_path: str) -> bool:
    """
    Captures a full page screenshot using Playwright's async API in headless Chromium.
    Uses 'domcontentloaded' as wait strategy (more reliable than 'networkidle' for
    modern SPAs and sites with continuous background requests like Paytm, Flipkart, etc.).
    Saves screenshot to save_path and returns True on success, False on failure.
    """
    dir_name = os.path.dirname(save_path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent=REAL_USER_AGENT,
                # Accept all languages to avoid redirect to regional pages
                locale="en-US",
                extra_http_headers={
                    "Accept-Language": "en-US,en;q=0.9",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                }
            )
            page = await context.new_page()

            # Use 'domcontentloaded' — works for any real-world site including SPAs.
            # 'networkidle' times out on sites like Paytm which have continuous polling.
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=45000)
            except Exception:
                # Last-ditch attempt with even more lenient 'commit' strategy
                try:
                    await page.goto(url, wait_until="commit", timeout=30000)
                except Exception as e2:
                    logger.error(f"Navigation failed for {url}: {e2}")
                    await browser.close()
                    return False

            # Extra wait to let JS render initial content (important for SPAs)
            try:
                await page.wait_for_timeout(2500)
            except Exception:
                pass

            await page.screenshot(path=save_path, full_page=False)
            await browser.close()
            return True

    except Exception as e:
        logger.error(f"Error capturing screenshot for {url} → {save_path}: {e}", exc_info=True)
        return False


async def get_page_html(url: str) -> str:
    """
    Uses Playwright to fetch the fully-rendered HTML of a page (including JS-rendered content).
    Falls back to empty string on failure.
    This is more reliable than requests.get() for modern SPAs (React, Angular, Next.js, etc.)
    """
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent=REAL_USER_AGENT,
                locale="en-US",
                extra_http_headers={
                    "Accept-Language": "en-US,en;q=0.9",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                }
            )
            page = await context.new_page()
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=45000)
            except Exception:
                try:
                    await page.goto(url, wait_until="commit", timeout=30000)
                except Exception as e2:
                    logger.error(f"HTML fetch navigation failed for {url}: {e2}")
                    await browser.close()
                    return ""

            try:
                await page.wait_for_timeout(2500)
            except Exception:
                pass

            html = await page.content()
            await browser.close()
            return html
    except Exception as e:
        logger.error(f"Error fetching page HTML for {url}: {e}", exc_info=True)
        return ""


def screenshot_sync(url: str, save_path: str) -> bool:
    """
    Synchronous wrapper for take_screenshot using asyncio.run.
    """
    try:
        return asyncio.run(take_screenshot(url, save_path))
    except Exception as e:
        logger.error(f"Error in synchronous screenshot execution for {url}: {e}", exc_info=True)
        return False


def get_page_html_sync(url: str) -> str:
    """
    Synchronous wrapper for get_page_html using asyncio.run.
    """
    try:
        return asyncio.run(get_page_html(url))
    except Exception as e:
        logger.error(f"Error in synchronous HTML fetch for {url}: {e}", exc_info=True)
        return ""
