import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError

from fastapi import FastAPI
from jobspy import scrape_jobs

app = FastAPI()
API_KEY = os.environ.get("API_KEY", "changeme")

# Total time budget for one /jobs request. Kept below the n8n HTTP node's
# 120s timeout so the API always answers before the caller gives up.
REQUEST_BUDGET_SECONDS = float(os.environ.get("REQUEST_BUDGET_SECONDS", "90"))

# Google rate-limits datacenter IPs hard (429 / captcha wall) when scraped
# in parallel. Allow only one Google scrape at a time across all concurrent
# requests; a request that can't get the slot in time skips Google and still
# returns the other sites' results.
GOOGLE_SLOT = threading.Semaphore(1)


def _scrape_site(site, kwargs, deadline):
    if site == "google":
        wait = deadline - time.monotonic()
        if wait <= 0 or not GOOGLE_SLOT.acquire(timeout=wait):
            raise RuntimeError("skipped: google scrape slot busy (rate-limit protection)")
        try:
            df = scrape_jobs(site_name=[site], **kwargs)
        finally:
            GOOGLE_SLOT.release()
    else:
        df = scrape_jobs(site_name=[site], **kwargs)
    if df is None or df.empty:
        return []
    return df.fillna("").to_dict(orient="records")


@app.get("/")
def root():
    return {"ok": True}


@app.get("/jobs")
def get_jobs(
    key: str,
    sites: str = "linkedin,indeed,google,glassdoor",
    search: str = "",
    location: str = "",
    results_wanted: int = 25,
    hours_old: int = 24,
    country_indeed: str = "canada",
    is_remote: bool = False,
):
    if key != API_KEY:
        return {"error": "unauthorized"}

    site_list = [s.strip() for s in sites.split(",") if s.strip()]
    if not site_list:
        return []

    kwargs = dict(
        search_term=search,
        location=location,
        results_wanted=results_wanted,
        hours_old=hours_old,
        country_indeed=country_indeed,
        is_remote=is_remote,
        linkedin_fetch_description=True,
    )

    deadline = time.monotonic() + REQUEST_BUDGET_SECONDS

    # Each site scrapes independently: one blocked or slow site (usually
    # Google) must not take down the whole search.
    pool = ThreadPoolExecutor(max_workers=len(site_list))
    futures = {site: pool.submit(_scrape_site, site, kwargs, deadline) for site in site_list}

    jobs = []
    errors = {}
    seen_links = set()
    for site, future in futures.items():
        wait = max(deadline - time.monotonic(), 1.0)
        try:
            for job in future.result(timeout=wait):
                link = str(job.get("job_url") or "")
                if link in seen_links:
                    continue
                if link:
                    seen_links.add(link)
                jobs.append(job)
        except FutureTimeoutError:
            errors[site] = f"timed out ({int(REQUEST_BUDGET_SECONDS)}s request budget)"
        except Exception as e:
            errors[site] = str(e)[:300]
    # Don't block the response on threads still stuck scraping.
    pool.shutdown(wait=False, cancel_futures=True)

    if jobs or len(errors) < len(site_list):
        return jobs
    # Every site failed — keep the old error shape so the n8n workflow's
    # "all searches failed" alarm still fires.
    return {"error": "; ".join(f"{s}: {m}" for s, m in errors.items())[:1000]}
