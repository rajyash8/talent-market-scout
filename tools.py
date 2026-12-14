import time
import re
import html
import requests

from langchain_core.tools import tool

JOBICY_BASE_URL = "https://jobicy.com/api/jobs"


def clean_html(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return " ".join(html.unescape(text).split())


@tool
def search_jobs(
    role: str,
    location: str = "",
    country: str = "",
    max_days_old: int = 7,
    pages: int = 2
) -> dict:
    """Search real remote job postings using Jobicy.

    role: Job title or search keywords.
    location: Jobicy geographic slug, such as
        usa, canada, europe, apac or india.
        Use an empty string for unfiltered geography.
    country: Optional country code.
    max_days_old: Jobicy covers the last 7 days.
    pages: Maximum number of pages to fetch.
    """

    jobs = {}
    errors = []

    params = {
        "count": 50,
        "tag": role,
        "order": "match"
    }

    if location:
        params["geo"] = location.lower().strip()

    pages = max(1, min(pages, 5))
    has_more = False

    for page in range(pages):

        data = None

        for attempt in range(3):
            try:
                response = requests.get(
                    JOBICY_BASE_URL,
                    params=params,
                    timeout=20
                )

                if response.status_code in (429, 503):
                    if attempt < 2:
                        retry_after = response.headers.get(
                            "Retry-After", ""
                        )

                        wait = (
                            int(retry_after)
                            if retry_after.isdigit()
                            else 2 ** attempt
                        )

                        if wait > 60:
                            errors.append(
                                "API requested a long retry delay."
                            )
                            break

                        time.sleep(wait)
                        continue

                response.raise_for_status()
                data = response.json()

                if data.get("success") is False:
                    errors.append(
                        data.get("error", "API error")
                    )
                    data = None

                break

            except requests.HTTPError as e:
                errors.append(
                    f"HTTP error: {e.response.status_code}"
                )
                break

            except requests.RequestException as e:
                if attempt < 2:
                    time.sleep(2 ** attempt)
                else:
                    errors.append(type(e).__name__)

            except ValueError:
                errors.append("Invalid API response")
                break

        if data is None:
            break

        for job in data.get("jobs", []):

            job_id = str(job.get("id", ""))

            if not job_id:
                continue

            jobs[job_id] = {
                "id": job_id,
                "title": job.get("jobTitle", ""),
                "company": job.get("companyName", ""),
                "location": job.get("jobGeo", ""),
                "description": clean_html(
                    job.get("jobDescription", "")
                ),
                "salary_min": job.get("salaryMin"),
                "salary_max": job.get("salaryMax"),
                "salary_currency": job.get("salaryCurrency"),
                "salary_period": job.get("salaryPeriod"),
                "seniority": job.get("jobLevel"),
                "job_type": job.get("jobType", []),
                "created": job.get("pubDate"),
                "url": job.get("url"),
                "source": "Jobicy"
            }

        cursor = data.get("nextCursor")
        has_more = bool(cursor)

        if not cursor:
            break

        params["cursor"] = cursor
        time.sleep(1)

    return {
        "jobs": list(jobs.values()),
        "fetched_count": len(jobs),
        "total_available": None,
        "has_more": has_more,
        "errors": errors,
        "source": "https://jobicy.com",
        "limitations": [
            "Remote job postings only.",
            "Feed covers the last seven days.",
            "Geography represents remote work eligibility.",
            "Keyword matches require relevance validation.",
            "Total market size is not provided by the API."
        ]
    }