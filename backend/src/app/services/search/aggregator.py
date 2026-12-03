import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException

from src.app.db.models import JobFound, Profile, UserSettings, UserJobMatch
from src.app.services.email_extractor import extract_emails_from_text, select_best_hiring_email
from src.app.services.matching.matcher import MatchingEngine
from src.app.services.local_tasks import report_progress
from src.app.services.search.quality import SearchPolicy, country_codes, evidence, location_countries
from src.app.services.search.candidate import SearchBasis, resolve_candidate
from src.app.services.search.linkedin import LinkedInProvider
from src.app.services.search.indeed import IndeedProvider
from src.app.services.search.google import GoogleJobsProvider
from src.app.services.search.greenhouse import GreenhouseProvider

logger = logging.getLogger(__name__)

def _extract_country_codes(preferred_countries):
    return country_codes(preferred_countries)


def build_resume_guided_queries(
    profile: Optional[Profile],
    user_settings: Optional[UserSettings],
    explicit_query: Optional[str] = None,
) -> List[str]:
    """
    Build search queries from:
    1. Explicit user query / job_details ("what type of work they do")
    2. Target roles
    3. Resume skills & projects
    """
    if explicit_query and explicit_query.strip():
        return [explicit_query.strip()]

    queries: List[str] = []
    target_roles = (user_settings.target_roles if user_settings and user_settings.target_roles else []) or []
    job_details = (user_settings.job_details if user_settings else "") or ""
    skills = (profile.skills if profile and profile.skills else []) or []
    projects = (profile.projects if profile and profile.projects else []) or []

    # Extract concise tech stack from projects
    project_terms: List[str] = []
    for proj in projects[:4]:
        if isinstance(proj, dict):
            for t in proj.get("technologies") or []:
                if isinstance(t, str) and t.strip():
                    project_terms.append(t.strip())
            if proj.get("name"):
                words = [w for w in re.findall(r"[a-zA-Z0-9+#.]{3,}", proj["name"]) if w.lower() not in ("app", "system", "project", "platform")]
                project_terms.extend(words[:2])

    # Extract concise focus terms from job_details
    detail_terms = [
        w for w in re.findall(r"[a-zA-Z0-9+#.]{3,}", job_details)
        if w.lower() not in ("want", "work", "jobs", "looking", "with", "that", "this", "have", "type")
    ]

    top_skills = skills[:2]
    top_proj = list(dict.fromkeys(project_terms))[:2]

    for role in target_roles[:2]:
        if role and role.strip():
            queries.append(role.strip())
            if top_skills:
                queries.append(f"{role.strip()} {top_skills[0]}".strip())

    if detail_terms:
        queries.append(" ".join(detail_terms[:3]))

    if top_proj:
        base_role = target_roles[0] if target_roles else (top_skills[0] if top_skills else "Software Engineer")
        queries.append(f"{base_role} {top_proj[0]}".strip())

    if not queries:
        if top_skills:
            queries.append(f"{' '.join(top_skills[:2])} Developer")
        else:
            queries.append("Software Engineer")

    return list(dict.fromkeys(q for q in queries if q))[:4]


class SearchAggregator:
    """Connects to LinkedIn, Indeed, Google, and Greenhouse to gather and score jobs."""

    def __init__(self):
        self.linkedin = LinkedInProvider()
        self.indeed = IndeedProvider()
        self.google = GoogleJobsProvider()
        self.greenhouse = GreenhouseProvider()

    async def run_aggregation(
        self,
        db: Session,
        query: str,
        country: str = "us",
        user_id: Optional[str] = None,
        policy: Optional[SearchPolicy] = None,
    ) -> Dict[str, Any]:
        """Run LinkedIn, Indeed, Google, and Greenhouse concurrently and persist new jobs."""
        logger.info(f"Running 4-source aggregation (LinkedIn, Indeed, Google, Greenhouse) for '{query}' [{country}]")

        policy = policy or SearchPolicy((country,))
        greenhouse_companies = None
        serpapi_key = None
        enabled = set()
        linkedin_session = None
        indeed_session = None
        if user_id and db:
            u_set = db.query(UserSettings).filter(UserSettings.user_id == user_id).first()
            if u_set:
                if u_set.greenhouse_companies:
                    greenhouse_companies = u_set.greenhouse_companies
                serpapi_key = u_set.serpapi_api_key
                if u_set.enabled_connectors is not None:
                    enabled = {c.lower() for c in u_set.enabled_connectors}
                if not u_set.is_linkedin_connected:
                    enabled.discard("linkedin")
                else:
                    linkedin_session = u_set.linkedin_session_path
                if not u_set.is_indeed_connected:
                    enabled.discard("indeed")
                else:
                    indeed_session = u_set.indeed_session_path

        providers = []
        tasks = []
        if "linkedin" in enabled:
            providers.append(self.linkedin)
            tasks.append(self.linkedin.search(query, country=country, session_path=linkedin_session, limit=6))
        if "indeed" in enabled:
            providers.append(self.indeed)
            tasks.append(self.indeed.search(query, country=country, session_path=indeed_session, limit=6))
        if "google" in enabled:
            providers.append(self.google)
            tasks.append(self.google.search(query, country=country, serpapi_key=serpapi_key, limit=6))
        if "greenhouse" in enabled:
            providers.append(self.greenhouse)
            tasks.append(self.greenhouse.search(query, country=country, companies=greenhouse_companies, limit=6))

        if not tasks:
            return {"new_count": 0, "job_ids": [], "source_status": {}}

        gathered = await asyncio.gather(*(asyncio.wait_for(task, timeout=20) for task in tasks), return_exceptions=True)

        all_opportunities: List[Dict[str, Any]] = []
        source_status: Dict[str, Dict[str, Any]] = {}
        for provider, res in zip(providers, gathered):
            if isinstance(res, Exception):
                logger.error(f"Provider {provider.source_name} failed: {res}")
                source_status[provider.source_name] = {
                    "source": provider.source_name,
                    "status": "error",
                    "count": 0,
                    "detail": "Source timed out; other sources remain available." if isinstance(res, asyncio.TimeoutError) else "Source could not be checked.",
                }
            else:
                all_opportunities.extend(res)
                source_status[provider.source_name] = dict(provider.last_status)

        filtered = {}
        new_records_count = 0
        touched_job_ids: List[int] = []
        seen_urls = set()

        for opp in all_opportunities:
            url = (opp.get("url") or "").strip()
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)

            raw = dict(opp.get("raw_data") or {})
            raw["search_quality"] = evidence(opp.get("location"), raw, datetime.now(timezone.utc).isoformat())
            rejection = policy.rejection(opp.get("location"), raw)
            if rejection:
                filtered[rejection] = filtered.get(rejection, 0) + 1
                rejected = db.query(JobFound).filter(JobFound.url == url).first()
                if rejected:
                    rejected.raw_data = raw
                    rejected.location = opp.get("location")
                    rejected.country = next(iter(raw["search_quality"]["countries"]), "unknown")
                continue
            actual_countries = raw["search_quality"]["countries"]
            actual_country = next(code for code in actual_countries if code in policy.countries)
            existing = db.query(JobFound).filter(JobFound.url == url).first()
            if existing:
                for field in ("title", "company", "location", "description", "apply_url", "salary"):
                    if opp.get(field) is not None:
                        setattr(existing, field, opp[field])
                existing.country = actual_country
                existing.raw_data = raw
                touched_job_ids.append(existing.id)
                continue

            description = opp.get("description") or ""
            company = opp.get("company") or "Company"

            # Extract ONLY genuine HR emails found in posting content (never fabricate)
            extracted_emails = extract_emails_from_text(description)
            company_email = select_best_hiring_email(extracted_emails, company)
            apply_method = "email" if company_email else "playwright"

            job_record = JobFound(
                title=opp.get("title") or "Untitled Role",
                company=company,
                company_email=company_email,
                extracted_emails=extracted_emails,
                location=opp.get("location"),
                country=actual_country,
                description=description,
                url=url,
                apply_url=opp.get("apply_url") or url,
                apply_method=apply_method,
                salary=opp.get("salary"),
                source=opp.get("source") or "Greenhouse",
                opportunity_type=opp.get("opportunity_type") or "job",
                raw_data=raw,
            )
            db.add(job_record)
            db.flush()
            new_records_count += 1
            touched_job_ids.append(job_record.id)

        db.commit()

        return {
            "new_count": new_records_count,
            "job_ids": touched_job_ids,
            "filtered": filtered,
            "source_status": source_status,
        }

    async def run_preferences_guided_search(
        self,
        db: Session,
        user_id: str,
        explicit_query: Optional[str] = None,
        explicit_country: Optional[str] = None,
        search_basis: SearchBasis = "resume",
        selected_countries: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Full whiteboard pipeline:
        1. Read extracted Resume details & projects + user job_details & target preferences.
        2. Query LinkedIn, Indeed, Google, and Greenhouse.
        3. Score every discovered job against the user's Resume & projects and persist scores.
        """
        profile = db.query(Profile).filter(Profile.user_id == user_id).first()
        user_settings = db.query(UserSettings).filter(UserSettings.user_id == user_id).first()

        countries = country_codes(selected_countries if selected_countries is not None else [explicit_country] if explicit_country else user_settings.preferred_countries if user_settings else [])
        report_progress("profile", ("Reading your resume and LinkedIn profiles" if search_basis == "both" else f"Reading your {search_basis} profile"))
        profile, matching_settings = await resolve_candidate(search_basis, profile, user_settings)
        queries = build_resume_guided_queries(profile, matching_settings, explicit_query=explicit_query)
        if search_basis == "both" and not explicit_query and profile.headline:
            # Keep LinkedIn in the bounded search even when saved resume roles fill the query budget.
            queries = list(dict.fromkeys([queries[0], profile.headline, *queries[1:]]))[:4]
        policy = SearchPolicy(tuple(countries))
        total_new = 0
        merged_sources = {}
        candidate_job_ids = []
        filtered = {}
        semaphore = asyncio.Semaphore(2)
        # One focused query per country; Both keeps one query from each candidate source.
        searches = [(country, query) for country in countries for query in queries[:2 if search_basis == "both" else 1]]
        finished = 0

        async def discover(country, query):
            nonlocal finished
            async with semaphore:
                report_progress("search", f"Searching {country.upper()} · {finished}/{len(searches)} searches checked")
                worker = SearchAggregator()
                try:
                    result = await worker.run_aggregation(db=db, query=query, country=country, user_id=user_id, policy=policy)
                    report_progress("search", f"Checked {country.upper()} · {len(result['job_ids'])} candidates, {sum(result.get('filtered', {}).values())} filtered out")
                    return country, result
                finally:
                    finished += 1

        workers = [asyncio.create_task(discover(country, query)) for country, query in searches]
        try:
            done, pending = await asyncio.wait(workers, timeout=40)
        except asyncio.CancelledError:
            for worker in workers:
                worker.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
            raise
        for worker in pending:
            worker.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
        for worker in done:
            try:
                country, agg = worker.result()
            except Exception:
                logger.exception("Discovery source failed")
                merged_sources[f"Search {len(merged_sources) + 1}"] = {"source": "Discovery", "status": "error", "count": 0, "detail": "A source could not be checked."}
                continue
            total_new += agg["new_count"]
            candidate_job_ids.extend(agg["job_ids"])
            for reason, count in agg.get("filtered", {}).items():
                filtered[reason] = filtered.get(reason, 0) + count
            for source, info in agg["source_status"].items():
                merged_sources[f"{source} · {country.upper()}"] = {**info, "country": country}
        if pending:
            merged_sources["Time limit"] = {"source": "Discovery", "status": "partial", "count": 0, "detail": f"{len(pending)} searches exceeded the time budget. Available results are shown."}

        if not merged_sources:
            raise HTTPException(400, "Connect at least one job source in Plugins before searching.")
        if not any(info.get("status") == "ok" for info in merged_sources.values()):
            raise HTTPException(502, "No job source could be checked. Reconnect your sources in Plugins or try again shortly.")
        report_progress("search", f"Discovery checked · {len(set(candidate_job_ids))} candidates, {sum(filtered.values())} filtered out")
        # Score this search only, using deterministic matching; no per-job model requests.
        matcher = MatchingEngine()
        jobs_to_score = db.query(JobFound).filter(JobFound.id.in_(set(candidate_job_ids))).all()
        jobs_to_score = [job for job in jobs_to_score if not policy.rejection(job.location, job.raw_data)]
        scored_count = 0
        shortlist_count = 0
        # Replace this user's shortlist for the searched countries; do not mix old role searches.
        previous_rows = db.query(JobFound.id, JobFound.location).join(UserJobMatch, UserJobMatch.job_id == JobFound.id).filter(UserJobMatch.user_id == user_id).all()
        previous_ids = [job_id for job_id, location in previous_rows if set(location_countries(location)).intersection(countries)]
        db.query(UserJobMatch).filter(UserJobMatch.user_id == user_id, UserJobMatch.job_id.in_(previous_ids)).delete(synchronize_session=False)

        for index, job in enumerate(jobs_to_score, 1):
            report_progress("matching", f"Matching opportunities · {index} of {len(jobs_to_score)}")
            eval_res = await matcher.evaluate_job_match(
                db=db, user_id=user_id, job_id=job.id,
                candidate_profile=profile, candidate_settings=matching_settings, allow_llm=False,
            )
            score_pct = eval_res["score_pct"]
            if score_pct >= policy.min_match_score:
                shortlist_count += 1
            else:
                filtered['low_match'] = filtered.get('low_match', 0) + 1
            reasons = [("Matched using resume + LinkedIn profiles." if search_basis == "both" else f"Matched using {search_basis} profile."), *eval_res["reasons"]]

            existing_match = (
                db.query(UserJobMatch)
                .filter(UserJobMatch.user_id == user_id, UserJobMatch.job_id == job.id)
                .first()
            )
            if existing_match:
                existing_match.match_score = score_pct
                existing_match.match_reasons = reasons
            else:
                db.add(UserJobMatch(
                    user_id=user_id,
                    job_id=job.id,
                    match_score=score_pct,
                    match_reasons=reasons,
                ))

            scored_count += 1

        try:
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.error(f"Failed to persist job match scores: {exc}")
            raise HTTPException(500, "Could not save the search results. Please try again.") from exc

        report_progress("complete", f"Search complete · {min(shortlist_count, policy.max_results)} shortlisted")
        return {
            "new_opportunities_found": total_new,
            "total_scored": scored_count,
            "shortlist_count": min(shortlist_count, policy.max_results),
            "search_basis": search_basis,
            "queries_used": list(dict.fromkeys(query for _, query in searches)),
            "countries_used": countries,
            "filtered": filtered,
            "result_limit": policy.max_results,
            "matching_mode": "fast",
            "source_status": merged_sources,
        }
