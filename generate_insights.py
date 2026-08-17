"""Aggregate verified research into dashboard-ready insights."""

import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parent

def run() -> dict:
    # 1. Load verified results safely (handles both List format and Dict format)
    verified_payload = json.loads((ROOT / "verified_results.json").read_text(encoding="utf-8"))
    
    if isinstance(verified_payload, list):
        apps = verified_payload
        metrics = {}
    else:
        apps = verified_payload.get("apps", verified_payload.get("data", []))
        metrics = verified_payload.get("metrics", {})
        
    # 2. Fallback: If apps is somehow empty, grab them from the research file
    if not apps and (ROOT / "research_results.json").exists():
        apps = json.loads((ROOT / "research_results.json").read_text(encoding="utf-8"))

    # 3. Calculate insights
    auth = Counter(method for app in apps for method in app.get("auth_methods", []))
    by_category = defaultdict(Counter)
    blockers = Counter()
    
    for app in apps:
        by_category[app.get("category", "Unknown")][app.get("self_serve_vs_gated", "Unknown")] += 1
        verdict = app.get("buildability_verdict", "")
        if isinstance(verdict, str) and verdict.lower().startswith("blocker:"):
            blockers[verdict.split(":", 1)[1].strip()] += 1
            
    category_access = {category: dict(counts) for category, counts in sorted(by_category.items())}
    
    top_auth = auth.most_common(1)[0][0] if auth else 'Unknown'
    gated_count = sum(1 for a in apps if a.get('self_serve_vs_gated') == 'Gated/Partner')
    
    insights = {
        "total_apps": len(apps), 
        "dominant_auth_methods": auth.most_common(),
        "category_access": category_access, 
        "common_blockers": blockers.most_common(),
        "metrics": metrics,
        "headline_insights": [
            f"{len(apps)} apps mapped across {len(category_access)} operating categories.",
            f"{top_auth} is the most observed auth pattern.",
            f"{gated_count} apps require partner or sales access.",
        ]
    }
    
    (ROOT / "insights.json").write_text(json.dumps(insights, indent=2), encoding="utf-8")
    return insights

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))