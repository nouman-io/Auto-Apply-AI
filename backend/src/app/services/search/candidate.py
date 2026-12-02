"""Resolve one explicit candidate source without changing the saved resume."""
import os
from typing import Literal

from fastapi import HTTPException

from src.app.services.search.linkedin_profile import read_linkedin_profile

SearchBasis = Literal['resume', 'linkedin']


async def resolve_candidate(basis: SearchBasis, resume, user_settings):
    if basis == 'resume':
        if not resume or not (resume.raw_resume_text or '').strip():
            raise HTTPException(400, 'Upload a resume in Profile before searching by Resume.')
        return resume, user_settings
    if basis != 'linkedin':
        raise HTTPException(400, 'Choose Resume or LinkedIn profile before searching.')
    if not user_settings or not user_settings.is_linkedin_connected:
        raise HTTPException(409, 'Connect LinkedIn in Plugins before searching by LinkedIn profile.')
    session_path = user_settings.linkedin_session_path
    if not session_path or not os.path.isfile(session_path):
        raise HTTPException(409, 'LinkedIn session is missing. Reconnect LinkedIn in Plugins.')
    profile = await read_linkedin_profile(session_path)
    # Copy values into a plain object: never mutate an ORM settings instance.
    from types import SimpleNamespace
    values = {key: value for key, value in vars(user_settings).items() if not key.startswith('_')}
    search_settings = SimpleNamespace(**values)
    search_settings.target_roles = [profile.headline] if profile.headline else []
    search_settings.job_details = profile.summary
    return profile, search_settings
