from fastapi import FastAPI
from jobspy import scrape_jobs
import os

app = FastAPI()
API_KEY = os.environ.get("API_KEY", "changeme")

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
    try:
        df = scrape_jobs(
            site_name=sites.split(","),
            search_term=search,
            location=location,
            results_wanted=results_wanted,
            hours_old=hours_old,
            country_indeed=country_indeed,
            is_remote=is_remote,
            linkedin_fetch_description=True,
        )
        if df is None or df.empty:
            return []
        return df.fillna("").to_dict(orient="records")
    except Exception as e:
        return {"error": str(e)}
