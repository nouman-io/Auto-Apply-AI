import ipaddress
import logging
import os
import re
import uuid
from urllib.parse import urlparse

from playwright.async_api import async_playwright
from src.app.core.config import settings
from src.app.services.local_tasks import report_progress

logger = logging.getLogger(__name__)


def is_linkedin_url(url: str) -> bool:
    host = (urlparse(url).hostname or '').lower()
    return host == 'linkedin.com' or host.endswith('.linkedin.com')


def confirmed_submission(text: str) -> bool:
    return bool(re.search(r'\b(application (?:was |has been )?(?:sent|submitted|received)|thank you for applying)\b', text, re.I))


def handoff_url(url: str) -> str | None:
    parsed = urlparse(url)
    host = (parsed.hostname or '').lower()
    if parsed.scheme != 'https' or not host or parsed.username or parsed.password or host == 'localhost' or host.endswith('.local'):
        return None
    try:
        if not ipaddress.ip_address(host).is_global:
            return None
    except ValueError:
        pass
    return url


class FormFillerService:
    def __init__(self):
        self.screenshot_dir = os.path.abspath(os.path.join(settings.UPLOAD_DIR, 'screenshots'))
        os.makedirs(self.screenshot_dir, exist_ok=True)

    async def _visible(self, scope, selector):
        matches = scope.locator(selector)
        for index in range(await matches.count()):
            candidate = matches.nth(index)
            if await candidate.is_visible():
                return candidate
        return None

    async def _fill_known_fields(self, scope, candidate, resume_path, cover_letter):
        name_parts = (candidate.get('name') or '').split()
        count = 0
        for field in await scope.locator('input, textarea').all():
            kind = (await field.get_attribute('type') or '').lower()
            if kind == 'file':
                label = await field.evaluate("el => Array.from(el.labels || []).map(l => l.innerText).join(' ')")
                hints = ' '.join([(await field.get_attribute(key) or '') for key in ('name', 'id', 'aria-label')]) + ' ' + label
                if resume_path and os.path.isfile(resume_path) and any(word in hints.lower() for word in ('resume', 'cv')):
                    await field.set_input_files(resume_path)
                    count += 1
                continue
            if kind in ('hidden', 'checkbox', 'radio', 'submit', 'button') or not await field.is_visible():
                continue
            # Read the associated label without interpolating untrusted IDs into selectors.
            label = await field.evaluate("el => Array.from(el.labels || []).map(l => l.innerText).join(' ')")
            attrs = [(await field.get_attribute(key) or '') for key in ('name', 'id', 'placeholder', 'aria-label')]
            hint = (' '.join(attrs) + ' ' + label).lower()
            value = None
            if 'first' in hint and 'name' in hint:
                value = name_parts[0] if name_parts else None
            elif 'last' in hint and 'name' in hint:
                value = ' '.join(name_parts[1:])
            elif ('name' in hint and not any(word in hint for word in ('company', 'employer', 'username'))):
                value = candidate.get('name')
            elif kind == 'email' or 'email' in hint:
                value = candidate.get('email')
            elif kind == 'tel' or 'phone' in hint or 'mobile' in hint:
                value = candidate.get('phone')
            elif 'linkedin' in hint:
                value = candidate.get('linkedin')
            elif 'github' in hint:
                value = candidate.get('github')
            elif 'portfolio' in hint or 'website' in hint:
                value = candidate.get('portfolio')
            elif 'cover' in hint and 'letter' in hint:
                value = cover_letter
            if value and not (await field.input_value()).strip():
                await field.fill(value)
                count += 1
        return count

    async def _needs_answers(self, scope):
        return await scope.locator('input, select, textarea').evaluate_all('''fields => fields.some(el => {
            if (el.type === 'hidden' || el.disabled) return false;
            const visible = el.type === 'file' || el.getClientRects().length > 0;
            const required = el.required || el.getAttribute('aria-required') === 'true';
            return visible && required && (!el.checkValidity() || !el.value.trim());
        })''') or bool(await scope.locator('[aria-invalid="true"], .artdeco-inline-feedback--error').count())

    async def auto_fill_application(self, application_url, candidate_info, resume_path=None,
                                    cover_letter_content=None, storage_state_path=None):
        result = {'success': False, 'status': 'action_required', 'action_required': True,
                  'screenshot_path': None, 'error_message': None, 'handoff_url': handoff_url(application_url or '')}
        if not handoff_url(application_url or ''):
            result['error_message'] = 'A supported public HTTPS application URL is required.'
            return result
        linkedin = is_linkedin_url(application_url)
        if linkedin and (not storage_state_path or not os.path.isfile(storage_state_path)):
            result['error_message'] = 'Reconnect LinkedIn in Plugins before using Easy Apply.'
            return result
        async with async_playwright() as playwright:
            browser = None
            submitted = False
            try:
                browser = await playwright.chromium.launch(headless=settings.PLAYWRIGHT_HEADLESS, timeout=settings.PLAYWRIGHT_TIMEOUT)
                options = {'viewport': {'width': 1280, 'height': 900}}
                if storage_state_path and os.path.isfile(storage_state_path):
                    options['storage_state'] = storage_state_path
                context = await browser.new_context(**options)
                page = await context.new_page()
                report_progress('opening', 'Opening the application page')
                await page.goto(application_url, wait_until='domcontentloaded', timeout=settings.PLAYWRIGHT_TIMEOUT)
                await page.wait_for_timeout(1000)
                path = urlparse(page.url).path.lower()
                if any(marker in path for marker in ('/login', '/checkpoint', '/challenge', '/authwall')) or await page.locator('iframe[src*="captcha"]').count():
                    result['error_message'] = 'The job portal needs sign-in or security verification. Open the posting to continue manually.'
                    return result
                scope = page
                if linkedin:
                    # LinkedIn listings are not application forms: open Easy Apply first.
                    easy = await self._visible(page, 'button.jobs-apply-button:has-text("Easy Apply"), button:has-text("Easy Apply")')
                    if not easy:
                        external = await self._visible(page, 'a.jobs-apply-button, a:has-text("Apply")')
                        if external:
                            target = await external.get_attribute('href')
                            result['handoff_url'] = handoff_url(target or '') or result['handoff_url']
                        result['error_message'] = 'This listing uses an employer website or has no available Easy Apply form. Open the application page to continue.'
                        return result
                    await easy.click()
                    scope = page.locator('.jobs-easy-apply-modal, [role="dialog"]').first
                    await scope.wait_for(state='visible', timeout=10000)
                else:
                    trigger = await self._visible(page, 'a:has-text("Apply for this job"), button:has-text("Apply for this job"), button:has-text("Apply now")')
                    if trigger:
                        await trigger.click()
                        await page.wait_for_timeout(700)
                for step in range(1, 9):
                    report_progress('filling', f'Preparing application details · step {step}')
                    filled = await self._fill_known_fields(scope, candidate_info, resume_path, cover_letter_content)
                    filename = f'{uuid.uuid4()}.png'
                    screenshot = os.path.join(self.screenshot_dir, filename)
                    await page.screenshot(path=screenshot)
                    result['screenshot_path'] = f'/uploads/screenshots/{filename}'
                    if await self._needs_answers(scope):
                        result['error_message'] = 'Required answers or a document need your review. Open the application page to complete them; no application was submitted.'
                        return result
                    if linkedin:
                        submit = await self._visible(scope, 'button[aria-label="Submit application"], button:has-text("Submit application")')
                    else:
                        submit = await self._visible(scope, 'button[type="submit"], input[type="submit"], #submit_app, #submit-button')
                    if submit:
                        # Avoid submitting a listing/search form that has no candidate fields.
                        if not linkedin and not filled:
                            result['error_message'] = 'No supported candidate form was found. Open the application page to continue.'
                            return result
                        report_progress('submitting', 'Submitting the completed application')
                        submitted = True
                        await submit.click()
                        report_progress('verifying', 'Checking the application confirmation')
                        for _ in range(12):
                            notices = await page.locator('h1, h2, h3, [role="status"], [role="alert"]').all_text_contents()
                            if any(confirmed_submission(text) for text in notices):
                                await page.screenshot(path=screenshot)
                                result.update(success=True, status='submitted_verified', action_required=False, error_message=None)
                                return result
                            await page.wait_for_timeout(500)
                        if await self._needs_answers(page):
                            result['error_message'] = 'The portal rejected or needs more answers. Review the form before trying again.'
                            submitted = False
                            return result
                        result.update(status='submission_unknown', action_required=True,
                                      error_message='Submission was attempted but no confirmation was found. Check the portal before retrying to avoid duplicates.')
                        return result
                    next_button = await self._visible(scope, 'button[aria-label="Continue to next step"], button[aria-label="Review your application"], button:has-text("Next"), button:has-text("Review")') if linkedin else None
                    if not next_button:
                        result['error_message'] = 'This application step needs manual review. Open the application page to continue; no application was submitted.'
                        return result
                    await next_button.click()
                    await page.wait_for_timeout(700)
                result['error_message'] = 'The application has additional steps that need manual review.'
                return result
            except Exception:
                logger.exception('Browser application could not be completed')
                result.update(status='submission_unknown' if submitted else 'action_required',
                              error_message='Could not confirm submission. Check the portal before retrying.' if submitted else 'Could not open or complete this application. Open the posting to continue manually.')
                return result
            finally:
                if browser:
                    await browser.close()
