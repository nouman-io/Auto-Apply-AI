import asyncio, os
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
        page = await browser.new_page(viewport={'width': 1280, 'height': 900})
        requests = []
        errors = []
        available = True
        fail_search = False
        page.on('pageerror', lambda error: errors.append(str(error)))
        polls = 0
        async def api(route):
            nonlocal polls
            path = route.request.url
            if path.endswith('/search/start'):
                requests.append(route.request.post_data_json)
                polls = 0
                data = {'task_id': 'fixture-search', 'status': 'running'}
            elif '/tasks/fixture-search' in path:
                polls += 1
                if fail_search:
                    data = {'status': 'failed', 'error': 'Reconnect LinkedIn in Plugins.'}
                elif polls < 2:
                    data = {'status': 'running'}
                else:
                    data = {'status': 'completed', 'result': {'message': 'Matched jobs', 'source_status': {}}}
            elif '/resumes/profile' in path:
                if not available:
                    await route.fulfill(status=404, json={'detail': 'No resume'})
                    return
                data = {'summary': 'Python developer', 'skills': ['Python'], 'projects': [], 'experience': [], 'education': []}
            elif '/users/settings' in path:
                data = {'enabled_connectors': ['linkedin'], 'is_linkedin_connected': available}
            elif '/search/opportunities' in path: data = {'items': []}
            elif '/auto-apply/quota' in path: data = {'today_applied': 0, 'daily_max': 15}
            elif '/auto-apply/status' in path: data = {'status': 'idle'}
            elif '/notifications' in path: data = {'items': [], 'unread_count': 0}
            else: data = {}
            await route.fulfill(json=data)
        await page.route('**/api/v1/**', api)
        await page.goto(os.getenv('TEST_APP_URL', 'http://127.0.0.1:3000') + '/opportunities', wait_until='networkidle')
        await page.get_by_role('button', name='Find Jobs', exact=True).first.click()
        dialog = page.get_by_role('dialog')
        await dialog.wait_for()
        assert await dialog.get_by_role('button', name='Find matching jobs').is_disabled()
        assert not requests
        await dialog.get_by_role('radio', name='My LinkedIn profile').check()
        await page.screenshot(path='/tmp/linkedin-search-choice.png')
        await dialog.get_by_role('button', name='Find matching jobs').click()
        await dialog.wait_for(state='hidden')
        assert requests[-1] == {'search_basis': 'linkedin'}, requests
        await page.get_by_role('button', name='Find Jobs', exact=True).first.click()
        await dialog.get_by_role('radio', name='My resume').check()
        await dialog.get_by_role('button', name='Find matching jobs').click()
        await dialog.wait_for(state='hidden')
        assert requests[-1] == {'search_basis': 'resume'}, requests
        await page.set_viewport_size({'width': 390, 'height': 844})
        await page.get_by_role('button', name='Find Jobs', exact=True).first.click()
        box = await dialog.bounding_box()
        assert box['x'] >= 0 and box['x'] + box['width'] <= 390, box
        await page.keyboard.press('Escape')
        await dialog.wait_for(state='hidden')
        fail_search = True
        await page.get_by_role('button', name='Find Jobs', exact=True).first.click()
        await dialog.get_by_role('radio', name='My LinkedIn profile').check()
        await dialog.get_by_role('button', name='Find matching jobs').click()
        await dialog.get_by_role('alert').wait_for()
        assert 'Reconnect' in await dialog.get_by_role('alert').inner_text()
        await page.keyboard.press('Escape')
        available = False
        await page.reload()
        await page.get_by_role('button', name='Find Jobs', exact=True).first.click()
        assert await dialog.get_by_role('radio', name='My resume').is_disabled()
        assert await dialog.get_by_role('radio', name='My LinkedIn profile').is_disabled()
        assert await dialog.get_by_role('button', name='Find matching jobs').is_disabled()
        assert not errors, errors
        print('PASS: choice required; LinkedIn/resume payloads; missing profiles; error recovery; mobile layout; Escape; no page errors')
        await browser.close()

asyncio.run(main())
