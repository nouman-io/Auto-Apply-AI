from fastapi import APIRouter, Depends
from src.app.core.security import get_current_user
from src.app.db.models import User
from src.app.services.local_tasks import get_task, cancel_search

router = APIRouter(prefix='/tasks', tags=['tasks'])


@router.get('/{task_id}')
async def task_status(task_id: str, user: User = Depends(get_current_user)):
    return get_task(task_id, user.id)


@router.post('/{task_id}/cancel')
async def stop_search(task_id: str, user: User = Depends(get_current_user)):
    return cancel_search(task_id, user.id)
