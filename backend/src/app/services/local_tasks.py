"""Bounded local tasks for browser operations that outlast an HTTP request.

Single-process development only: restart loses task status. This is not a durable queue.
"""
import asyncio
import logging
import time
import uuid
from fastapi import HTTPException

logger = logging.getLogger(__name__)
_tasks = {}
_workers = set()


def start_task(owner: str, kind: str, work):
    for task_id, state in list(_tasks.items()):
        if state['status'] != 'running' and time.monotonic() - state['created'] > 1800:
            del _tasks[task_id]
        elif state['owner'] == owner and state['kind'] == kind and state['status'] == 'running':
            return {'task_id': task_id, 'status': 'running'}
    if len(_tasks) >= 200:
        raise HTTPException(503, 'Too many pending operations. Please try again later.')
    task_id = uuid.uuid4().hex
    state = {'owner': owner, 'kind': kind, 'created': time.monotonic(), 'status': 'running'}
    _tasks[task_id] = state

    async def run():
        try:
            state['result'] = await asyncio.wait_for(work(), timeout=600)
            state['status'] = 'completed'
        except HTTPException as exc:
            state.update(status='failed', error=str(exc.detail), error_status=exc.status_code)
        except asyncio.TimeoutError:
            state.update(status='failed', error='Operation timed out. Return to Plugins to check the connection, then try again.', error_status=504)
        except Exception:
            logger.exception('Local %s operation failed', kind)
            state.update(status='failed', error='Operation failed. Please try again; reconnect LinkedIn if needed.', error_status=500)
        except asyncio.CancelledError:
            state.update(status='failed', error='Server stopped before the operation finished.', error_status=503)
            raise
    worker = asyncio.create_task(run())
    _workers.add(worker)
    worker.add_done_callback(_workers.discard)
    return {'task_id': task_id, 'status': 'running'}


def get_task(task_id: str, owner: str):
    state = _tasks.get(task_id)
    if not state or state['owner'] != owner:
        raise HTTPException(404, 'Operation no longer available. The server may have restarted; refresh and check the result before retrying.')
    return {key: value for key, value in state.items() if key not in ('owner', 'created', 'kind')}
