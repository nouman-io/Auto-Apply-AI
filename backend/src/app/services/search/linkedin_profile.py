"""Read only the signed-in member's own career information, once per search."""
from types import SimpleNamespace
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from fastapi import HTTPException

from src.app.core.config import settings
from src.app.services.resume_parser import rule_based_parse


def parse_linkedin_profile(markup: str) -> SimpleNamespace:
    soup = BeautifulSoup(markup, 'html.parser')
    main = soup.select_one('main')
    if not main or not main.select_one('h1'):
        raise HTTPException(422, 'LinkedIn profile could not be read. Reconnect LinkedIn and try again.')
    headline_node = main.select_one('.text-body-medium.break-words')
    headline = headline_node.get_text(' ', strip=True) if headline_node else ''
    sections = []
    for section in main.select('section'):
        heading = section.select_one('h2')
        if not heading:
            continue
        label = heading.get_text(' ', strip=True).lower()
        kind = next((name for name in ('about', 'experience', 'education', 'skills', 'projects') if label == name or label == f'{name} {name}'), None)
        if not kind:
            continue
        for hidden in section.select('[aria-hidden="true"], script, style, button'):
            hidden.decompose()
        text = section.get_text('\n', strip=True)
        sections.append(f"{'Summary' if kind == 'about' else kind.title()}\n{text}")
    if not headline and not sections:
        raise HTTPException(422, 'LinkedIn career information is unavailable. Complete your profile or choose Resume.')
    text = f'Summary\n{headline}\n' + '\n'.join(sections)
    parsed = rule_based_parse(text[:30000])
    return SimpleNamespace(**parsed, headline=headline)


async def read_linkedin_profile(session_path: str) -> SimpleNamespace:
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = None
        try:
            browser = await p.chromium.launch(headless=settings.PLAYWRIGHT_HEADLESS, timeout=settings.PLAYWRIGHT_TIMEOUT)
            context = await browser.new_context(storage_state=session_path)
            page = await context.new_page()
            await page.goto('https://www.linkedin.com/in/me/', wait_until='domcontentloaded', timeout=settings.PLAYWRIGHT_TIMEOUT)
            url = urlparse(page.url)
            if url.hostname != 'www.linkedin.com' or not url.path.startswith('/in/'):
                raise HTTPException(409, 'LinkedIn session expired or needs verification. Reconnect in Plugins.')
            await page.locator('main h1').wait_for(timeout=settings.PLAYWRIGHT_TIMEOUT)
            # Reveal lazy-rendered career sections without following arbitrary profile links.
            for _ in range(3):
                await page.evaluate('window.scrollBy(0, window.innerHeight)')
                await page.wait_for_timeout(400)
            return parse_linkedin_profile(await page.content())
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(502, 'Could not read LinkedIn profile. Reconnect in Plugins and try again.') from None
        finally:
            if browser:
                await browser.close()
