import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from src.app.api.search import router
from src.app.core.security import get_current_user
from src.app.db.database import Base, get_db
from src.app.db.models import User, Profile, UserSettings, JobFound, UserJobMatch


class SearchAPITests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.db.add(User(id='test', email='test@example.com'))
        self.db.add(Profile(user_id='test', raw_resume_text='Python developer', skills=['Python'], projects=[], experience=[], education=[], summary='Backend developer'))
        self.db.add(UserSettings(user_id='test', enabled_connectors=['linkedin'], target_roles=['Backend Developer'], preferred_countries=['pk'], is_linkedin_connected=True, linkedin_session_path='/private/test'))
        self.db.add(JobFound(id=1, title='Python Developer', company='Example', url='https://example.com/jobs/1', source='LinkedIn', description='Python APIs remote'))
        self.db.commit()
        app = FastAPI()
        app.include_router(router)
        async def database():
            return self.db
        async def user():
            return SimpleNamespace(id='test')
        app.dependency_overrides[get_db] = database
        app.dependency_overrides[get_current_user] = user
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url='http://test')
        self.aggregation = patch('src.app.services.search.aggregator.SearchAggregator.run_aggregation', new_callable=AsyncMock,
                                 return_value={'new_count': 1, 'job_ids': [1], 'source_status': {'LinkedIn': {'status': 'ok', 'count': 1}}})
        self.aggregate = self.aggregation.start()
        self.llm = patch('src.app.services.matching.matcher.is_llm_configured', return_value=False)
        self.llm.start()

    async def asyncTearDown(self):
        self.aggregation.stop()
        self.llm.stop()
        await self.client.aclose()
        self.db.close()
        self.engine.dispose()

    async def test_choice_is_required_and_validated(self):
        for payload in ({}, {'search_basis': 'other'}):
            self.assertEqual((await self.client.post('/search/trigger', json=payload)).status_code, 422)
        self.aggregate.assert_not_awaited()

    async def test_resume_search_uses_resume_for_matching(self):
        result = await self.client.post('/search/trigger', json={'search_basis': 'resume'})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()['search_basis'], 'resume')
        match = self.db.query(UserJobMatch).one()
        self.assertTrue(any('Python' in reason for reason in match.match_reasons))
        self.assertEqual(match.match_reasons[0], 'Matched using resume profile.')

    async def test_linkedin_search_uses_linkedin_without_overwriting_resume(self):
        snapshot = SimpleNamespace(headline='Frontend Developer', summary='React frontend', skills=['React'], projects=[], experience=[], education=[])
        with patch('src.app.services.search.candidate.os.path.isfile', return_value=True), patch('src.app.services.search.candidate.read_linkedin_profile', new_callable=AsyncMock, return_value=snapshot) as read:
            result = await self.client.post('/search/trigger', json={'search_basis': 'linkedin'})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()['queries_used'][0], 'Frontend Developer')
        read.assert_awaited_once()
        match = self.db.query(UserJobMatch).one()
        self.assertEqual(match.match_reasons[0], 'Matched using linkedin profile.')
        self.assertFalse(any('Skills match' in reason for reason in match.match_reasons))
        self.assertLess(match.match_score, 20)
        self.assertEqual(self.db.query(Profile).one().skills, ['Python'])
        self.assertEqual(self.db.query(UserSettings).one().target_roles, ['Backend Developer'])

    async def test_profile_failure_stops_search_and_is_actionable(self):
        result = await self.client.post('/search/trigger', json={'search_basis': 'linkedin'})
        self.assertEqual(result.status_code, 409)
        self.aggregate.assert_not_awaited()


class TaskLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_long_operation_returns_id_before_completion_and_keeps_result(self):
        import asyncio
        from src.app.services.local_tasks import start_task, get_task
        gate = asyncio.Event()
        async def work():
            await gate.wait()
            return {'message': 'connected'}
        started = start_task('test', 'connection', work)
        self.assertEqual(get_task(started['task_id'], 'test')['status'], 'running')
        gate.set()
        await asyncio.sleep(0.01)
        self.assertEqual(get_task(started['task_id'], 'test')['result']['message'], 'connected')

    async def test_task_results_are_owner_scoped_and_errors_preserved(self):
        import asyncio
        from fastapi import HTTPException
        from src.app.services.local_tasks import start_task, get_task
        async def work():
            raise HTTPException(409, 'Reconnect LinkedIn in Plugins.')
        started = start_task('owner', 'search', work)
        with self.assertRaises(HTTPException):
            get_task(started['task_id'], 'other')
        await asyncio.sleep(0.01)
        self.assertEqual(get_task(started['task_id'], 'owner')['error'], 'Reconnect LinkedIn in Plugins.')
