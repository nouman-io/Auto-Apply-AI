import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException
from src.app.services.search.candidate import resolve_candidate
from src.app.services.search.linkedin_profile import parse_linkedin_profile


class CandidateTests(unittest.IsolatedAsyncioTestCase):
    async def test_resume_requires_uploaded_content(self):
        with self.assertRaises(HTTPException) as ctx:
            await resolve_candidate('resume', SimpleNamespace(raw_resume_text=''), None)
        self.assertEqual(ctx.exception.status_code, 400)

    async def test_resume_does_not_read_linkedin(self):
        resume = SimpleNamespace(raw_resume_text='Python developer')
        with patch('src.app.services.search.candidate.read_linkedin_profile', new_callable=AsyncMock) as read:
            candidate, _ = await resolve_candidate('resume', resume, None)
        self.assertIs(candidate, resume)
        read.assert_not_awaited()

    async def test_linkedin_requires_connection(self):
        with self.assertRaises(HTTPException):
            await resolve_candidate('linkedin', None, SimpleNamespace(is_linkedin_connected=False))

    async def test_linkedin_does_not_mix_resume_or_saved_roles(self):
        cfg = SimpleNamespace(is_linkedin_connected=True, linkedin_session_path='/private/session',
                              target_roles=['Accountant'], job_details='Finance', preferred_countries=['pk'])
        snapshot = SimpleNamespace(summary='Python developer', skills=['Python'], projects=[], experience=[], education=[], headline='Backend Developer')
        with patch('src.app.services.search.candidate.os.path.isfile', return_value=True), patch('src.app.services.search.candidate.read_linkedin_profile', new_callable=AsyncMock, return_value=snapshot):
            candidate, search_cfg = await resolve_candidate('linkedin', SimpleNamespace(skills=['Excel']), cfg)
        self.assertEqual(candidate.skills, ['Python'])
        self.assertEqual(search_cfg.target_roles, ['Backend Developer'])
        self.assertEqual(cfg.target_roles, ['Accountant'])
        self.assertEqual(search_cfg.preferred_countries, ['pk'])


class ProfileParsingTests(unittest.TestCase):
    def test_extracts_career_sections_without_navigation(self):
        profile = parse_linkedin_profile('''<nav>Notifications</nav><main><h1>Ada Example</h1>
        <div class="text-body-medium break-words">Backend Developer</div>
        <section><h2>About</h2><p>Building Python APIs</p></section>
        <section><h2>Skills</h2><p>Python</p><p>SQL</p></section>
        <section><h2>People also viewed</h2><p>Accountant Excel</p></section></main>''')
        self.assertIn('Python', profile.skills)
        self.assertEqual(profile.headline, 'Backend Developer')
        self.assertNotIn('Accountant', profile.summary)

    def test_empty_or_login_html_is_not_a_profile(self):
        for markup in ('<main>Sign in</main>', '<main><h1>Ada</h1></main>'):
            with self.assertRaises(HTTPException):
                parse_linkedin_profile(markup)


class LinkedInSessionTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_session_does_not_use_guest_search(self):
        from src.app.services.search.linkedin import LinkedInProvider
        provider = LinkedInProvider()
        with patch.object(provider, '_search_guest', new_callable=AsyncMock) as guest:
            self.assertEqual(await provider.search('Python', session_path='/missing/session.json'), [])
        guest.assert_not_awaited()
        self.assertEqual(provider.last_status['status'], 'auth_required')

    async def test_browser_failure_does_not_hide_as_guest_results(self):
        from src.app.services.search.linkedin import LinkedInProvider
        provider = LinkedInProvider()
        with patch('src.app.services.search.linkedin.os.path.isfile', return_value=True), patch.object(provider, '_search_authenticated', new_callable=AsyncMock, return_value=None), patch.object(provider, '_search_guest', new_callable=AsyncMock) as guest:
            self.assertEqual(await provider.search('Python', session_path='/private/session'), [])
        guest.assert_not_awaited()
        self.assertEqual(provider.last_status['status'], 'error')


class LinkedInReturnTests(unittest.IsolatedAsyncioTestCase):
    async def test_return_window_navigates_to_plugins_and_is_not_closed_immediately(self):
        import asyncio
        from src.app.services.search.connector_auth import return_to_plugins, _return_windows
        page = AsyncMock()
        browser = AsyncMock()
        playwright = AsyncMock()
        closed = asyncio.Event()
        async def wait_for_close(*args, **kwargs):
            await closed.wait()
        page.wait_for_event.side_effect = wait_for_close
        connection = {'return_browser': (browser, playwright, page)}
        await return_to_plugins(connection, 'http://localhost:3000/plugins?linkedin_connected=true')
        page.goto.assert_awaited_once()
        self.assertTrue(page.goto.call_args.args[0].endswith('/plugins?linkedin_connected=true'))
        browser.close.assert_not_awaited()
        self.assertNotIn('return_browser', connection)
        closed.set()
        await asyncio.gather(*list(_return_windows))
        browser.close.assert_awaited_once()
        playwright.stop.assert_awaited_once()
