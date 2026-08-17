"""Research app API viability with DuckDuckGo, public pages, and Groq."""

import csv
import json
import re
import time
import random
from pathlib import Path
from typing import Any, Dict, Iterable, List

import requests
from bs4 import BeautifulSoup
from ddgs import DDGS
from groq import Groq

from models import AppResearch

ROOT = Path(__file__).parent
INPUT_FILE = ROOT / "apps.csv"
OUTPUT_FILE = ROOT / "research_results.json"
MODEL = "openai/gpt-oss-20b"
def read_apps(path: Path = INPUT_FILE) -> List[Dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))

def search_urls(app: Dict[str, str], max_results: int = 2) -> List[str]:
    app_name = app["app_name"]
    hint = app.get("website_hint", "")
    try:
        query = f"{app_name} developer API documentation authentication"
        with DDGS() as ddgs:
            results = ddgs.text(query, max_results=max_results)
            urls = [item.get("href") or item.get("url") for item in results if item.get("href") or item.get("url")]
            if urls:
                return urls
    except Exception:
        pass
    if hint:
        base_url = hint if hint.startswith("http") else f"https://{hint}"
        base_url = base_url.split("/docs")[0].split("/developers")[0].split("/api")[0]
        return [base_url, f"{base_url}/docs", f"{base_url}/developers", f"{base_url}/api"]
    return []

def scrape_page(url: str, timeout: int = 15) -> str:
    try:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": "API-Viability-Research/1.0"})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for element in soup(["script", "style", "noscript", "svg", "header", "footer", "nav"]):
            element.decompose()
        text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
        return text[:6000]
    except Exception:
        return ""

def llm_research(client: Groq, app: Dict[str, str], evidence: str, urls: List[str]) -> AppResearch:
    safe_evidence = evidence[:6000]
    prompt = f"""You are an API research analyst analyzing {app['app_name']}.
Extract the following into valid JSON. Do not wrap in markdown blocks (```json). Return raw JSON only.
- description: 1 sentence, STRICTLY max 150 chars.
- auth_methods: list (e.g. ["OAuth2", "API Key"])
- self_serve_vs_gated: "Self-serve Free", "Self-serve Paid", "Gated/Partner", or "Unknown"
- api_surface: "REST", "GraphQL", "None", or "Unknown"
- api_breadth: "Broad", "Narrow", or "Unknown"
- has_mcp: true or false
- buildability_verdict: "Ready" or "Blocker: [reason]"

Evidence URLs: {urls}
Evidence text: {safe_evidence}
"""

    response = client.chat.completions.create(
        model=MODEL,
        temperature=0,
        max_tokens=1024, # <--- CRITICAL: Keeps output small so you don't hit the 200k limit!
        messages=[{"role": "user", "content": prompt}],
    )
    
    raw_content = response.choices[0].message.content.strip()
    raw_content = raw_content.replace("```json", "").replace("```", "").strip()
    if not raw_content.startswith("{"):
        match = re.search(r"\{.*\}", raw_content, re.DOTALL)
        if match:
            raw_content = match.group(0)

    payload = json.loads(raw_content)
    payload["app_name"] = app["app_name"]
    payload["category"] = app.get("category", "Unknown")
    payload["evidence_urls"] = urls
    payload["confidence_score"] = 0.85
    payload["verification_status"] = "Unverified"
    
    return AppResearch.model_validate(payload)

def fallback_record(app: Dict[str, str], urls: Iterable[str], error: Exception) -> AppResearch:
    return AppResearch(
        app_name=app["app_name"], category=app.get("category", "Unknown"),
        description="No description available.",
        evidence_urls=list(urls), buildability_verdict=f"Blocker: research error ({type(error).__name__})",
    )

def run() -> List[Dict[str, Any]]:
    client = Groq(api_key=os.environ.get("GROQ_API_KEY", ""))    
    processed_apps = set()
    results: List[Dict[str, Any]] = []
    if OUTPUT_FILE.exists():
        try:
            existing_data = json.loads(OUTPUT_FILE.read_text(encoding="utf-8"))
            results = existing_data
            processed_apps = {app["app_name"] for app in existing_data}
            print(f"🔄 Resuming: Already processed {len(processed_apps)} apps.")
        except Exception:
            pass
    
    for index, app in enumerate(read_apps(), start=1):
        if app["app_name"] in processed_apps:
            continue
            
        urls: List[str] = []
        try:
            urls = search_urls(app)
            time.sleep(random.uniform(2, 4))
            evidence = "\n\n".join(scrape_page(url) for url in urls if scrape_page(url))
            record = llm_research(client, app, evidence, urls)
        except Exception as error:
            print(f"[{index}] {app['app_name']}: {error}")
            record = fallback_record(app, urls, error)
            
        results.append(record.model_dump())
        OUTPUT_FILE.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results

if __name__ == "__main__":
    print(f"Saved {len(run())} records to {OUTPUT_FILE}")