"""Resolve one explicit candidate source without changing the saved resume."""
import os
import json
from types import SimpleNamespace
from typing import Literal

from fastapi import HTTPException

from src.app.services.search.linkedin_profile import read_linkedin_profile

SearchBasis = Literal['resume', 'linkedin', 'both']


async def resolve_candidate(basis: SearchBasis, resume, user_settings):
    if basis in ('resume', 'both'):
        if not resume or not (resume.raw_resume_text or '').strip():
            raise HTTPException(400, 'Upload a resume in Profile before searching by Resume.')
        if basis == 'resume':
            return resume, user_settings
    if basis not in ('linkedin', 'both'):
        raise HTTPException(400, 'Choose Resume, LinkedIn profile, or Both before searching.')
    if not user_settings or not user_settings.is_linkedin_connected:
        raise HTTPException(409, 'Connect LinkedIn in Plugins before searching by LinkedIn profile.')
    session_path = user_settings.linkedin_session_path
    if not session_path or not os.path.isfile(session_path):
        raise HTTPException(409, 'LinkedIn session is missing. Reconnect LinkedIn in Plugins.')
    profile = await read_linkedin_profile(session_path)
    # Copy values into a plain object: never mutate an ORM settings instance.
    values = {key: value for key, value in vars(user_settings).items() if not key.startswith('_')}
    search_settings = SimpleNamespace(**values)
    search_settings.target_roles = [profile.headline] if profile.headline else []
    search_settings.job_details = profile.summary
    if basis == 'both':
        def merge_items(first, second):
            result, seen = [], set()
            for item in list(first or []) + list(second or []):
                key = item.strip().casefold() if isinstance(item, str) else json.dumps(item, sort_keys=True)
                if key not in seen:
                    seen.add(key)
                    result.append(item)
            return result
        combined = {field: merge_items(getattr(resume, field, []), getattr(profile, field, []))
                    for field in ('skills', 'projects', 'experience', 'education')}
        combined['headline'] = profile.headline
        combined['summary'] = f"Resume: {resume.summary or ''}\nLinkedIn: {profile.summary or ''}"
        search_settings.target_roles = merge_items(getattr(user_settings, 'target_roles', []), search_settings.target_roles)
        search_settings.job_details = '\n'.join(filter(None, [getattr(user_settings, 'job_details', ''), profile.summary]))
        profile = SimpleNamespace(**combined)
    return profile, search_settings
