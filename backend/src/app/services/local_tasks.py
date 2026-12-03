"""Bounded local tasks for browser operations that outlast an HTTP request.

Single-process development only: restart loses task status. This is not a durable queue.
"""
import asyncio
import logging
import time
import uuid
from contextvars import ContextVar
from fastapi import HTTPException

logger = logging.getLogger(__name__)
_tasks = {}
_workers = set()
_handles = {}
_current_task = ContextVar('current_local_task', default=None)


def report_progress(phase: str, message: str):
    state = _current_task.get()
    if state is not None:
        events = state.get('progress', {}).get('events', [])
        state['progress'] = {'phase': phase, 'message': message,
                             'events': (events + [{'phase': phase, 'message': message}])[-20:]}



def start_task(owner: str, kind: str, work, request_key=None):
    for task_id, state in list(_tasks.items()):
        if state['status'] != 'running' and time.monotonic() - state['created'] > 1800:
            del _tasks[task_id]
        elif state['owner'] == owner and state['kind'] == kind and state['status'] == 'running':
            if state.get('request_key') != request_key:
                raise HTTPException(409, 'A search with different settings is already running. Stop it or wait before starting another.')
            return {'task_id': task_id, 'status': 'running'}
    if len(_tasks) >= 200:
        raise HTTPException(503, 'Too many pending operations. Please try again later.')
    task_id = uuid.uuid4().hex
    state = {'owner': owner, 'kind': kind, 'created': time.monotonic(), 'status': 'running', 'request_key': request_key}
    _tasks[task_id] = state

    async def run():
        token = _current_task.set(state)
        report_progress("starting", "Starting your request")
        try:
            state['result'] = await asyncio.wait_for(work(), timeout=600)
            state['status'] = 'completed'
        except HTTPException as exc:
            state.update(status='failed', error=str(exc.detail), error_status=exc.status_code)
        except asyncio.TimeoutError:
            state.update(status='failed', error='Operation timed out. Check the job portal or Plugins before retrying; an application may have been submitted.', error_status=504)
        except Exception:
            logger.exception('Local %s operation failed', kind)
            state.update(status='failed', error='Operation failed. Please try again; reconnect LinkedIn if needed.', error_status=500)
        except asyncio.CancelledError:
            state.update(status='cancelled' if kind == 'search' else 'failed', error='Search stopped.' if kind == 'search' else 'Operation interrupted. Check the job portal before retrying.', error_status=409)
            raise
        finally:
            _current_task.reset(token)
    worker = asyncio.create_task(run())
    _handles[task_id] = worker
    _workers.add(worker)
    worker.add_done_callback(lambda _: _handles.pop(task_id, None))
    worker.add_done_callback(_workers.discard)
    return {'task_id': task_id, 'status': 'running'}


def get_task(task_id: str, owner: str):
    state = _tasks.get(task_id)
    if not state or state['owner'] != owner:
        raise HTTPException(404, 'Operation no longer available. The server may have restarted; refresh and check the result before retrying.')
    return {key: value for key, value in state.items() if key not in ('owner', 'created', 'kind', 'request_key')}


def cancel_search(task_id: str, owner: str):
    get_task(task_id, owner)
    state = _tasks[task_id]
    if state['kind'] != 'search':
        raise HTTPException(409, 'Only discovery searches can be stopped here.')
    worker = _handles.get(task_id)
    if worker and state['status'] == 'running':
        state.update(status='cancelled', error='Search stopped.')
        worker.cancel()
    return get_task(task_id, owner)
