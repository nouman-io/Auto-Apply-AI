"""Deterministic discovery constraints. A query country is never location evidence."""
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

COUNTRIES = {
    'us': 'United States', 'ca': 'Canada', 'gb': 'United Kingdom', 'de': 'Germany',
    'nl': 'Netherlands', 'ch': 'Switzerland', 'se': 'Sweden', 'au': 'Australia',
    'sg': 'Singapore', 'ae': 'United Arab Emirates', 'sa': 'Saudi Arabia', 'jp': 'Japan',
    'ie': 'Ireland', 'fr': 'France', 'nz': 'New Zealand', 'dk': 'Denmark',
    'no': 'Norway', 'fi': 'Finland', 'in': 'India', 'pk': 'Pakistan', 'pl': 'Poland',
}
CITY_COUNTRIES = {
    'pk': ('karachi', 'lahore', 'islamabad', 'rawalpindi'),
    'gb': ('london', 'manchester', 'edinburgh', 'united kingdom', 'uk'),
    'us': ('united states', 'usa', 'us', 'san francisco', 'new york', 'seattle', 'salt lake city', 'boise'),
    'ca': ('toronto', 'vancouver', 'montreal'), 'de': ('berlin', 'munich', 'hamburg'),
    'nl': ('amsterdam', 'rotterdam'), 'ch': ('zurich', 'geneva'), 'se': ('stockholm',),
    'au': ('sydney', 'melbourne'), 'ae': ('dubai', 'abu dhabi', 'uae'), 'sa': ('riyadh',),
    'jp': ('tokyo',), 'ie': ('dublin',), 'fr': ('paris',), 'nz': ('auckland',),
    'dk': ('copenhagen',), 'no': ('oslo',), 'fi': ('helsinki',), 'in': ('bengaluru', 'bangalore', 'hyderabad', 'mumbai'),
    'pl': ('warsaw', 'krakow'),
}


def country_codes(values):
    codes = []
    for value in values or []:
        cleaned = re.sub(r'[\U0001F1E6-\U0001F1FF]', '', str(value)).strip().casefold()
        code = next((code for code, name in COUNTRIES.items() if cleaned in (code, name.casefold())), None)
        if not code:
            raise HTTPException(400, f'Unsupported country: {cleaned}. Choose a supported country in job preferences.')
        if code not in codes:
            codes.append(code)
    if not codes:
        raise HTTPException(400, 'Choose at least one country in Resume & Job Focus or the search form.')
    return codes


def location_countries(location):
    text = (location or '').casefold()
    codes = []
    for code, name in COUNTRIES.items():
        aliases = (name.casefold(), *CITY_COUNTRIES.get(code, ()))
        if any(re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', text) for alias in aliases):
            codes.append(code)
    # US state abbreviations are only evidence at the end of a city/state location.
    if not codes and re.search(r',\s*(?:AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY)(?:\s*\([^)]*\))?\s*$', location or ''):
        codes.append('us')
    return codes


def timestamp(value):
    if not value:
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        except ValueError:
            return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def relative_posted(value, now=None):
    now = now or datetime.now(timezone.utc)
    parsed = timestamp(value)
    if parsed:
        return parsed.isoformat()
    match = re.search(r'\b(\d+)\s*(minute|hour|day|week|month)s?\s+ago\b', value or '', re.I)
    if match:
        amount, unit = int(match[1]), match[2].lower()
        return (now - timedelta(seconds=amount * {'minute': 60, 'hour': 3600, 'day': 86400, 'week': 604800, 'month': 2592000}[unit])).isoformat()
    if re.search(r'\b(just posted|just now|today)\b', value or '', re.I):
        return now.isoformat()
    return None


def applicant_count(text):
    # "Be among the first 25" is an upper bound, not 25 actual applicants.
    if re.search(r'\bfirst\s+\d+\s+applicants', text or '', re.I):
        return None
    match = re.search(r'\b(?:over\s+)?([\d,]+)\+?\s+(?:people clicked apply|applicants|applications)\b', text or '', re.I)
    return int(match[1].replace(',', '')) if match else None


def evidence(location, raw, checked_at=None):
    raw = raw or {}
    quality = dict(raw.get('search_quality') or {})
    if checked_at:
        quality['checked_at'] = checked_at
    quality['countries'] = location_countries(location)
    quality.setdefault('posted_at', relative_posted(raw.get('datePosted') or raw.get('posted_at') or (raw.get('detected_extensions') or {}).get('posted_at')))
    quality.setdefault('expires_at', raw.get('validThrough'))
    quality.setdefault('applicants', raw.get('applicant_count'))
    quality.setdefault('closed', raw.get('closed') is True)
    return quality


@dataclass(frozen=True)
class SearchPolicy:
    countries: tuple[str, ...]
    max_results: int = 20
    max_age_days: int = 7
    max_applicants: int = 100
    min_match_score: int = 30

    def rejection(self, location, raw, now=None):
        now = now or datetime.now(timezone.utc)
        info = evidence(location, raw)
        if not set(info.get('countries') or []).intersection(self.countries):
            return 'country'
        if info.get('closed') is True:
            return 'closed'
        expires = timestamp(info.get('expires_at'))
        if expires and expires <= now:
            return 'expired'
        posted = timestamp(info.get('posted_at'))
        if posted and posted < now - timedelta(days=self.max_age_days):
            return 'old'
        applicants = info.get('applicants')
        if isinstance(applicants, (int, float)) and applicants >= self.max_applicants:
            return 'applicants'
        checked = timestamp(info.get('checked_at'))
        if not checked or checked < now - timedelta(hours=6):
            return 'unverified'
        return None
