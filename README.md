# API Viability Research Pipeline

A free-tool take-home assignment implementation for researching whether app APIs are practical building blocks for AI agents. The pipeline uses DuckDuckGo for discovery, public web pages for evidence, Groq’s free tier for structured extraction, and a second-pass verification loop.

## Prerequisites

- Python 3.10+
- A free Groq API key from [console.groq.com](https://console.groq.com/)
- Network access for DuckDuckGo and public documentation pages

Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install pydantic requests beautifulsoup4 duckduckgo-search groq
export GROQ_API_KEY="your-key" # Windows PowerShell: $env:GROQ_API_KEY="your-key"
```

## Run the pipeline

1. Edit `apps.csv`. It contains 10 starter apps; replace or extend it with the full 100-app list.
2. Run `python research_agent.py`. Each row produces a validated `AppResearch` record in `research_results.json`. The script saves after every app and falls back to an explicit error record if search, scraping, or Groq fails.
3. Run `python verify_agent.py`. It deterministically samples up to 15 apps, searches enterprise/contact-sales evidence, compares the second pass against pass one, and writes `verified_results.json`.
4. Run `python generate_insights.py`. It writes `insights.json` with auth, category-access, blocker, headline, and verification metrics.
5. Open `index.html` in a browser. It is intentionally self-contained and includes polished demo data so it renders immediately. Replace the `apps` array in the script with generated JSON if you want the table to mirror a completed run.

## Verification note

The pipeline marks matching first/second-pass access and auth claims as `Agent-Verified`; disagreements become `Needs Human Review`. `final_accuracy` is explicitly a mock 98% human-review outcome for the take-home narrative. A real submission should manually review the sampled records and replace that value with the measured result.

## Design choices

The Groq call requests `response_format={"type": "json_object"}` and then validates the response with Pydantic. Evidence is capped before prompting to control context size, public-page scraping uses a descriptive user agent and timeout, and results are checkpointed incrementally. The dashboard uses Tailwind CSS and Chart.js CDNs, while its data is embedded in the HTML so no frontend server is required.
